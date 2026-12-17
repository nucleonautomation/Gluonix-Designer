"""Choose the window backend once, before resolving concrete widget classes."""
from importlib import import_module
from threading import RLock

_lock = RLock()
_base = None
_modules = {'TK': '.X_Tk', 'WB': '.X_Surface'}
_pending = {}


def Select(Base=None):
    """Select TK or WB. Subsequent GUI calls reuse the first selection."""
    global _base
    with _lock:
        key = (_base or 'TK') if Base is None else str(Base).strip().upper()
        if key not in _modules:
            raise ValueError("Base must be 'TK' or 'WB'")
        if _base is None:
            implementation = import_module(_modules[key], __package__)
            globals()['Toolkit'] = implementation
            _base = key
        elif key != _base:
            raise RuntimeError(f'UI already uses {_base}. Start a new process for {key}.')
        return key


def __getattr__(name):
    if name not in ('Toolkit', 'Base', 'Desktop_Splash', 'Syntax', 'Grid'):
        raise AttributeError(name)
    key = Select()
    if name == 'Base':
        return key
    if name == 'Toolkit':
        return globals()['Toolkit']
    if name == 'Desktop_Splash':
        return key == 'TK'
    return import_module('.X_Grid' if name == 'Grid' else f'.X_{key}_Syntax', __package__)


class _PendingWidget(type):
    """A from-import must not choose the backend before GUI(Base=...)."""

    def _resolve(cls):
        Select()
        return getattr(import_module(cls._module_path, __package__), cls.__name__)

    def __call__(cls, *args, **kwargs):
        if cls.__name__ == 'GUI':
            Select(kwargs.get('Base'))
        return cls._resolve()(*args, **kwargs)

    def __getattr__(cls, name):
        if name.startswith('__'):
            raise AttributeError(name)
        return getattr(cls._resolve(), name)

    def __instancecheck__(cls, value):
        return isinstance(value, cls._resolve())

    def __subclasscheck__(cls, value):
        return issubclass(value, cls._resolve())

    def __new__(meta, name, bases, fields, **options):
        if not bases:
            return super().__new__(meta, name, bases, fields)
        actual = tuple(b._resolve() if isinstance(b, _PendingWidget) else b for b in bases)
        return type(actual[0])(name, actual, fields, **options)


def widget(name, module):
    with _lock:
        if _base is None:
            if name not in _pending:
                _pending[name] = _PendingWidget(name, (), {'__module__': __package__, '_module_path': module})
            return _pending[name]
    return getattr(import_module(module, __package__), name)
