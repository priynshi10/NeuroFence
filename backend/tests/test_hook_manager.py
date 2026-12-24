from backend.app.monitoring.hook_manager import HookManager


class FakeHandle:
    def __init__(self, fail=False):
        self.fail = fail
        self.removed = False

    def remove(self):
        if self.fail:
            raise RuntimeError("simulated removal failure")
        self.removed = True


class FakeModule:
    def __init__(self, handle):
        self.handle = handle
        self.calls = 0

    def register_forward_hook(self, callback):
        self.calls += 1
        return self.handle


def test_hook_registration_is_idempotent():
    manager = HookManager()
    handle = FakeHandle()
    module = FakeModule(handle)
    manager.register_forward_hook("layer.0", module, lambda *args: None)
    manager.register_forward_hook("layer.0", module, lambda *args: None)
    assert manager.active_hook_count == 1
    assert module.calls == 1
    assert manager.remove_all() == 1
    assert handle.removed


def test_hook_cleanup_attempts_all_handles_after_failure():
    manager = HookManager()
    bad, good = FakeHandle(fail=True), FakeHandle()
    manager.register_forward_hook("bad", FakeModule(bad), lambda *args: None)
    manager.register_forward_hook("good", FakeModule(good), lambda *args: None)
    assert manager.remove_all() == 1
    assert good.removed
    assert manager.active_hook_count == 0
    assert len(manager.removal_errors) == 1
