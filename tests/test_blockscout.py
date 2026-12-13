import subprocess
import sys

import pytest
from ape import config
from ape.exceptions import APINotImplementedError

from ape_blockscout import NETWORKS
from ape_blockscout.client import ClientFactory, get_blockscout_uri
from ape_blockscout.exceptions import (
    BlockscoutResponseError,
    BlockscoutTooManyRequestsError,
    UnsupportedEcosystemError,
    UnsupportedNetworkError,
    get_request_error,
)

# A map of each mock response to its contract name for testing `get_contract_type()`.
EXPECTED_CONTRACT_NAME_MAP = {
    "get_contract_response": "BoredApeYachtClub",
    "get_proxy_contract_response": "MIM-UST-f",
    "get_vyper_contract_response": "yvDAI",
}
TRANSACTION = "0x0da22730986e96aaaf5cedd5082fea9fd82269e41b0ee020d966aa9de491d2e6"
PUBLISH_GUID = "123"

# Every supported ecosystem / network combo as `[("ecosystem", "network") ... ]`
ecosystems_and_networks = [
    p
    for plist in [
        [(e, n) for n in nets] + [(e, f"{n}-fork") for n in nets] for e, nets in NETWORKS.items()
    ]
    for p in plist
]
base_url_test = pytest.mark.parametrize(
    ("ecosystem", "network", "url"),
    [
        # Base
        ("base", "mainnet", "base.blockscout.com"),
        ("base", "mainnet-fork", "base.blockscout.com"),
        # Ethereum
        ("ethereum", "mainnet", "eth.blockscout.com"),
        ("ethereum", "mainnet-fork", "eth.blockscout.com"),
        ("ethereum", "sepolia", "eth-sepolia.blockscout.com"),
        ("ethereum", "sepolia-fork", "eth-sepolia.blockscout.com"),
        # Gnosis
        ("gnosis", "mainnet", "gnosisscan.io"),
        ("gnosis", "mainnet-fork", "gnosisscan.io"),
        ("gnosis", "chiado", "gnosis-chiado.blockscout.com"),
        ("gnosis", "chiado-fork", "gnosis-chiado.blockscout.com"),
        # Optimism
        ("optimism", "mainnet", "explorer.optimism.io"),
        ("optimism", "mainnet-fork", "explorer.optimism.io"),
        ("optimism", "sepolia", "testnet-explorer.optimism.io"),
        ("optimism", "sepolia-fork", "testnet-explorer.optimism.io"),
        # Polygon
        ("polygon", "mainnet", "polygon.blockscout.com"),
        ("polygon", "mainnet-fork", "polygon.blockscout.com"),
    ],
)


@base_url_test
def test_get_address_url(ecosystem, network, url, address, get_explorer):
    expected = f"https://{url}/address/{address}"
    explorer = get_explorer(ecosystem, network)
    actual = explorer.get_address_url(address)
    assert actual == expected


@base_url_test
def test_get_transaction_url(ecosystem, network, url, get_explorer):
    expected = f"https://{url}/tx/{TRANSACTION}"
    explorer = get_explorer(ecosystem, network)
    actual = explorer.get_transaction_url(TRANSACTION)
    assert actual == expected


@pytest.mark.parametrize(("ecosystem", "network"), ecosystems_and_networks)
def test_get_contract_type_ecosystems_and_networks(
    mock_backend,
    ecosystem,
    network,
    get_explorer,
):
    # This test parametrizes getting contract types across ecosystem / network combos
    mock_backend.set_network(ecosystem, network)
    response = mock_backend.setup_mock_get_contract_type_response("get_contract_response")
    explorer = get_explorer(ecosystem, network)
    actual = explorer.get_contract_type(response.expected_address)
    contract_type_from_lowered_address = explorer.get_contract_type(
        response.expected_address.lower()
    )
    assert actual is not None
    assert actual == contract_type_from_lowered_address

    actual = actual.name
    expected = EXPECTED_CONTRACT_NAME_MAP[response.file_name]
    assert actual == expected


@pytest.mark.parametrize(
    "file_name", ["get_proxy_contract_response", ("get_vyper_contract_response")]
)
def test_get_contract_type_additional_types(mock_backend, file_name, explorer, mock_symbol):
    # This test parametrizes getting edge-case contract types.
    # NOTE: Purposely not merged with test above to avoid adding a new dimension
    #  to the parametrization.
    response = mock_backend.setup_mock_get_contract_type_response(file_name)
    mock_symbol(
        EXPECTED_CONTRACT_NAME_MAP[file_name]
    )  # Name comes from `symbol()` for Vyper contracts.
    actual = explorer.get_contract_type(response.expected_address).name
    expected = EXPECTED_CONTRACT_NAME_MAP[response.file_name]
    assert actual == expected


def test_get_contract_type_with_rate_limiting(mock_backend, explorer, mock_symbol):
    """
    This test ensures the rate limiting logic in the Explorer client works.
    """

    file_name = "get_vyper_contract_response"
    setter_upper = mock_backend.setup_mock_get_contract_type_response_with_throttling
    throttler, response = setter_upper(file_name)
    mock_symbol("yvDAI")

    # We still eventually get the response.
    actual = explorer.get_contract_type(response.expected_address).name
    expected = EXPECTED_CONTRACT_NAME_MAP[response.file_name]
    assert actual == expected
    assert throttler.counter == 2  # Prove that it actually throttled.


def test_too_many_requests_error(no_api_key, response):
    actual = str(BlockscoutTooManyRequestsError(response, "ethereum"))
    assert "BLOCKSCOUT_API_KEY" in actual
    assert ".." not in actual
    assert "'" not in actual


@pytest.mark.parametrize("ecosystem", NETWORKS.keys())
def test_config_ecosystem_exists(ecosystem):
    cfg = config.get_config("blockscout")
    assert hasattr(cfg, ecosystem), f"No configuration for ecosystem {ecosystem}"


def test_get_contract_type_vyper_without_provider(mock_backend, explorer, mocker):
    """
    The ``symbol()`` name enrichment is best-effort, e.g. when not connected.
    """
    response = mock_backend.setup_mock_get_contract_type_response("get_vyper_contract_response")
    mocker.patch(
        "ape_blockscout.explorer.ContractInstance", side_effect=RuntimeError("not connected")
    )
    actual = explorer.get_contract_type(response.expected_address)
    assert actual is not None
    assert actual.name == "Vyper_contract"


def test_get_contract_type_not_verified(mock_backend, explorer, address):
    # Blockscout responds with just the address for contracts that aren't verified.
    mock_backend.add_handler(
        "GET",
        "contract",
        {"module": "contract", "action": "getsourcecode", "address": address},
        return_value={"status": "1", "message": "OK", "result": [{"Address": address.lower()}]},
    )
    assert explorer.get_contract_type(address) is None


def test_get_contract_type_invalid_abi(mock_backend, explorer, address):
    mock_backend.add_handler(
        "GET",
        "contract",
        {"module": "contract", "action": "getsourcecode", "address": address},
        return_value={
            "status": "1",
            "message": "OK",
            "result": [{"ABI": "not json", "ContractName": "Foo"}],
        },
    )
    assert explorer.get_contract_type(address) is None


def test_get_contract_type_still_rate_limited_raises(mock_backend, explorer, mocker):
    """
    Being throttled on every retry must not look like an unverified contract.
    """
    sleep = mocker.patch("ape_blockscout.client.time.sleep")
    throttler, response = mock_backend.setup_mock_get_contract_type_response_with_throttling(
        "get_contract_response", retries=100
    )
    with pytest.raises(BlockscoutTooManyRequestsError):
        explorer.get_contract_type(response.expected_address)

    # Once per retry, but no pointless sleep after the final attempt.
    assert throttler.counter == 5
    assert sleep.call_count == 4


def test_rate_limit_and_retries_use_the_clients_ecosystem(mocker):
    """
    The config used must be the one for the client's ecosystem and must not
    require an active provider.
    """
    cfg = config.get_config("blockscout")
    client = ClientFactory("polygon", "mainnet").get_contract_client("0x" + "0" * 40)
    assert client._rate_limit == cfg.polygon.rate_limit
    assert client._retries == cfg.polygon.retries

    mocker.patch.object(cfg.polygon, "rate_limit", 1)
    mocker.patch.object(cfg.polygon, "retries", 3)
    assert client._rate_limit == 1
    assert client._retries == 3
    assert ClientFactory("base", "mainnet").get_contract_client("0x")._rate_limit == 5


@pytest.mark.parametrize(
    "text", ['{"message": "Too many requests. Increase limits now"}', "Max rate limit reached"]
)
def test_get_request_error_rate_limited(mocker, text):
    resp = mocker.MagicMock()
    resp.status_code = 200
    resp.text = text
    resp.json.return_value = {"message": text}
    assert isinstance(get_request_error(resp, "ethereum"), BlockscoutTooManyRequestsError)


def test_get_request_error_not_json(mocker):
    resp = mocker.MagicMock()
    resp.status_code = 502
    resp.text = "<html>Bad gateway</html>"
    resp.json.side_effect = ValueError("no json")
    actual = get_request_error(resp, "ethereum")
    assert isinstance(actual, BlockscoutResponseError)
    assert not isinstance(actual, BlockscoutTooManyRequestsError)
    assert "Bad gateway" in str(actual)


def test_publish_contract_not_supported(explorer, address):
    with pytest.raises(APINotImplementedError):
        explorer.publish_contract(address)


def test_get_blockscout_uri_unsupported():
    with pytest.raises(UnsupportedEcosystemError):
        get_blockscout_uri("arbitrum", "mainnet")

    with pytest.raises(UnsupportedNetworkError):
        get_blockscout_uri("polygon", "amoy")


@pytest.mark.parametrize(("ecosystem", "network"), ecosystems_and_networks)
def test_explorers_registered(ecosystem, network, get_explorer):
    # Every supported network (and its fork) resolves to the Blockscout explorer.
    explorer = get_explorer(ecosystem, network)
    assert explorer.__class__.__name__ == "Blockscout"


def test_account_transactions(mock_backend, address):
    response = mock_backend.setup_mock_account_transactions_response()
    client = ClientFactory("ethereum", "mainnet").get_account_client(
        "0x1e59ce931B4CFea3fe4B875411e280e173cB7A9C"
    )
    txns = list(client.get_all_normal_transactions())
    assert txns == response.json.return_value["result"]


def test_import_is_lazy():
    """
    Registering the plugin must not import the (heavy) explorer + client stack.
    """
    code = (
        "import sys, ape_blockscout;"
        "assert 'ape_blockscout.explorer' not in sys.modules;"
        "assert 'ape_blockscout.client' not in sys.modules;"
        "ape_blockscout.Blockscout;"
        "assert 'ape_blockscout.explorer' in sys.modules"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
