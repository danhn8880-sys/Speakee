from importlib.metadata import version, PackageNotFoundError
try:
    __version__ = version("chatterbox-tts")
except PackageNotFoundError:
    __version__ = "0.0.0"


from .tts import ChatterboxTTS
from .vc import ChatterboxVC
from .mtl_tts import ChatterboxMultilingualTTS, SUPPORTED_LANGUAGES