API_KEY_ENV_KEY_MAP = {
    "base": "BASE_BLOCKSCOUT_API_KEY",
    "ethereum": "ETH_BLOCKSCOUT_API_KEY",
    "gnosis": "GNOSIS_BLOCKSCOUT_API_KEY",
    "optimism": "OPTIMISM_BLOCKSCOUT_API_KEY",
    "polygon": "POLYGON_BLOCKSCOUT_API_KEY",
}

NETWORKS: dict[str, list[str]] = {
    "base": ["mainnet", "sepolia"],
    "ethereum": ["mainnet", "sepolia"],
    "gnosis": ["mainnet", "chiado"],
    "optimism": ["mainnet", "sepolia"],
    "polygon": ["mainnet"],
}

# Instances that no longer live at `https://<name>.blockscout.com`. The old hosts
# 301-redirect to these (which works for GET but silently turns POSTs into GETs),
# so use the canonical hosts directly. See https://chains.blockscout.com/api/chains.
EXPLORER_URI_OVERRIDES: dict[tuple[str, str], str] = {
    ("gnosis", "mainnet"): "https://gnosisscan.io",
    ("optimism", "mainnet"): "https://explorer.optimism.io",
    ("optimism", "sepolia"): "https://testnet-explorer.optimism.io",
}
