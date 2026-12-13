# Quick Start

The following blockchain explorers are supported in this plugin:

- [Base](https://base.blockscout.com/) for Base networks.
- [Ethereum](https://eth.blockscout.com/) for Ethereum networks.
- [Gnosis](https://gnosisscan.io/) for Gnosis networks (Chiado is at [gnosis-chiado.blockscout.com](https://gnosis-chiado.blockscout.com/)).
- [Optimism](https://explorer.optimism.io/) for Optimism networks.
- [Polygon](https://polygon.blockscout.com/) for Polygon POS networks.

## Dependencies

- [python3](https://www.python.org/downloads) version 3.10 or later.
- [Ape](https://docs.apeworx.io/ape/stable/) version 0.8 (`eth-ape>=0.8.1,<0.9`).

## Installation

### via `pip`

You can install the latest release via [`pip`](https://pypi.org/project/pip/):

```bash
pip install ape-blockscout
```

### via `uv`

You can also install it with [`uv`](https://docs.astral.sh/uv/):

```bash
uv pip install ape-blockscout
```

### from source

You can clone the repository for the most up-to-date version:

```bash
git clone https://github.com/ApeWorX/ape-blockscout.git
cd ape-blockscout
uv sync
```

## Quick Usage

## Set up the environment

Specify API keys as environment variables. You could put them in your shell's config like `~/.profile`
or use a tool like [direnv](https://direnv.net/) and store them locally in `.envrc`.

You can also specify multiple comma-separated keys, a random key will be chosen for each request.
This could be useful if you hit API rate limits.

Without a key, Blockscout throttles requests per IP address; when that happens the plugin retries with a back-off and then raises a rate-limit error that mentions the variable to set.
You can obtain an API key by registering with Blockscout at [dev.blockscout.com](https://dev.blockscout.com).

```bash
export BASE_BLOCKSCOUT_API_KEY=SAMPLE_KEY
export ETH_BLOCKSCOUT_API_KEY=SAMPLE_KEY
export GNOSIS_BLOCKSCOUT_API_KEY=SAMPLE_KEY
export OPTIMISM_BLOCKSCOUT_API_KEY=SAMPLE_KEY
export POLYGON_BLOCKSCOUT_API_KEY=SAMPLE_KEY
```

## Development

Please see the [contributing guide](CONTRIBUTING.md) to learn more how to contribute to this project.
Comments, questions, criticisms and pull requests are welcomed.
