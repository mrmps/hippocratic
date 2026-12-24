"""Read isolated numeric crops with the local Tesseract C API."""

import atexit
import ctypes as ct
from ctypes.util import find_library
from functools import cache
from threading import Lock

from PIL import Image, ImageOps

_lock = Lock()


@cache
def _reader(numeric=True):
    lib = ct.CDLL(find_library("tesseract") or "/opt/homebrew/lib/libtesseract.dylib")
    ptr, integer, string = ct.c_void_p, ct.c_int, ct.c_char_p

    def bind(name, result, *args):
        fn = getattr(lib, name)
        fn.argtypes = args
        fn.restype = result
        return fn

    create = bind("TessBaseAPICreate", ptr)
    delete = bind("TessBaseAPIDelete", None, ptr)
    init = bind("TessBaseAPIInit3", integer, ptr, string, string)
    configure = bind("TessBaseAPISetVariable", integer, ptr, string, string)
    segment = bind("TessBaseAPISetPageSegMode", None, ptr, integer)
    image = bind(
        "TessBaseAPISetImage", None, ptr, string, integer, integer, integer, integer
    )
    read = bind("TessBaseAPIGetUTF8Text", ptr, ptr)
    release = bind("TessDeleteText", None, ptr)
    api = create()
    if not api or init(api, None, b"eng"):
        delete(api)
        raise RuntimeError("Unable to initialize Tesseract with English data")
    if numeric and not configure(
        api, b"tessedit_char_whitelist", "0123456789.<>+-−".encode()
    ):
        delete(api)
        raise RuntimeError("Unable to configure Tesseract whitelist")
    segment(api, 7)  # PSM_SINGLE_LINE
    atexit.register(delete, api)

    def recognize(crop):
        im_height, im_width = crop.shape
        im = ImageOps.invert(Image.fromarray(crop)).resize(
            (round(im_width * 60 / im_height), 60), Image.Resampling.BICUBIC
        )
        image(api, im.tobytes(), im.width, im.height, 1, im.width)
        text = read(api)
        if not text:
            raise RuntimeError("Tesseract recognition failed")
        try:
            return ct.string_at(text).decode().strip()
        finally:
            release(text)

    return recognize


def infer(batch, numeric=True):
    with _lock:
        return list(map(_reader(numeric), batch))
