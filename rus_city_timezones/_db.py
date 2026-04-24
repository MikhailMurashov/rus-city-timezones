import functools
import importlib.resources
import pickle

_ALLOWED = {("builtins", name) for name in ("dict", "str", "int")}


class _SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) not in _ALLOWED:
            raise pickle.UnpicklingError(f"forbidden type: {module}.{name}")
        return super().find_class(module, name)


@functools.cache
def _load() -> dict:
    with (
        importlib.resources.files("rus_city_timezones.data")
        .joinpath("cities.pkl")
        .open("rb") as f
    ):
        return _SafeUnpickler(f).load()
