from utils.asr.base_asr_helper import BaseAsrHelper, AsrResult, BaseAsrHelperBuilder, AsrStatus
from utils.misc.exceptions import AIPackException, StatusCode


_task_counter = 0

class TestModeAsrHelper(BaseAsrHelper):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.test_mode = True

    def start_task(self, data: bytes = ..., data_url: str = ..., **kwargs) -> str:
        global _task_counter
        if data is not ...:
            pass
        elif data_url is not ...:
            pass
        else:
            raise AIPackException(StatusCode.PARAMS_INVALID, message="至少要提供data和data_url中的一个")

        _task_counter += 1
        return f"test-mode-task-{_task_counter}"

    def get_task_result(self, taskid: str) -> AsrResult:
        return AsrResult(
            status=AsrStatus.SUCCESS,
            text="test-mode output asr result text",
            data=None,
        )


helper = TestModeAsrHelper()

class TestModeAsrHelperBuilder(BaseAsrHelperBuilder):
    def name(self) -> str:
        return "test-mode"


    def create(self, **kwargs) -> BaseAsrHelper:
        return helper


    def __init__(self, **kwargs):
        super().__init__(**kwargs)
