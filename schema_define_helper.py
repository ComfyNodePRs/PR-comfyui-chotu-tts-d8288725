from comfy_api.latest import io

from .define import define


class SchemaDefineHelper:
    @staticmethod
    def voice_input(id: str, label: str, default: str) -> io.Combo.Input:
        return io.Combo.Input(
            id=id, display_name=label, options=define.voices, default=default
        )

    @staticmethod
    def text_input() -> io.String.Input:
        return io.String.Input(
            id="text",
            display_name="English text",
            multiline=True,
            default="Hello! This is a voice test from Chotu.",
        )

    @staticmethod
    def blend_input() -> io.Float.Input:
        return io.Float.Input(
            id="blend",
            display_name="Voice B weight",
            default=0.0,
            min=0.0,
            max=1.0,
            step=0.01,
            tooltip="0 uses A, 0.5 mixes equally, 1 uses B.",
        )
