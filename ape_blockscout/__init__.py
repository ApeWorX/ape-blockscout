from ape import plugins


# NOTE: Everything heavy is imported lazily so that merely having this plugin
#   installed does not slow down every `ape` invocation.
@plugins.register(plugins.ExplorerPlugin)
def explorers():
    from ape_blockscout.explorer import Blockscout
    from ape_blockscout.utils import NETWORKS

    for ecosystem_name in NETWORKS:
        for network_name in NETWORKS[ecosystem_name]:
            yield ecosystem_name, network_name, Blockscout
            yield ecosystem_name, f"{network_name}-fork", Blockscout


@plugins.register(plugins.Config)
def config_class():
    from ape_blockscout.config import BlockscoutConfig

    return BlockscoutConfig


def __getattr__(name: str):
    if name == "Blockscout":
        from ape_blockscout.explorer import Blockscout

        return Blockscout

    if name == "BlockscoutConfig":
        from ape_blockscout.config import BlockscoutConfig

        return BlockscoutConfig

    if name == "NETWORKS":
        from ape_blockscout.utils import NETWORKS

        return NETWORKS

    raise AttributeError(name)


__all__ = [
    "Blockscout",
    "BlockscoutConfig",
    "NETWORKS",
]
