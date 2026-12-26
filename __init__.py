from comfy_api.latest import ComfyExtension, io

from .chotu_tts_nodes import ChotuTTSLoader, ChotuTTSSynthesize


class ChotuTTSExtension(ComfyExtension):
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [ChotuTTSLoader, ChotuTTSSynthesize]


async def comfy_entrypoint() -> ChotuTTSExtension:
    return ChotuTTSExtension()


WEB_DIRECTORY = "./web"
__all__ = ["WEB_DIRECTORY", "comfy_entrypoint"]
