import json
from typing import Any

from ai.agents.paper_translate_agent.paper_translate_agent import PaperTranslateAgent
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateState
from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from utils.helpers.db_storage_helper import DBStorageHelper, RequestStatus
from utils.helpers.local_storage_helper import LocalStorageHelper, LocalStorageType
from utils.utils import get_uuid, safe_remove_local, settings


class AgentPaperTranslate(BaseCommand):
    def path(self) -> list[str]:
        return ["agent", "paper-translate"]

    def usage(self) -> str:
        return "agent paper-translate <file_cos_id>"

    def description(self) -> str:
        return "Translate the paper stored in **PRIVATE** cos bucket."

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 1:
            output_result("Usage: agent paper-translate <file_cos_id>")
            return

        tmp_root = settings.tmp_root

        agent = PaperTranslateAgent()
        pdf_cos_id = int(args[0])
        global_request_id = get_uuid()
        global_user_id = state['userid']
        global_ai_name = agent.name()
        output_result(f"agent request id={global_request_id}")
        local_helper = LocalStorageHelper()
        cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
        db_helper = DBStorageHelper()

        agent_state = PaperTranslateState()
        agent_state['_global_request_id'] = global_request_id
        agent_state['_global_user_id'] = global_user_id
        agent_state['_global_ai_name'] = global_ai_name
        agent_state['pdf_cos_id'] = pdf_cos_id

        config = {
            "configurable": {
                "thread_id": global_request_id,
                # "checkpoint_id": "1f0d9aab-cacd-6e0a-8007-a0256af8c3bb",
                # "checkpoint_ns": "transcribe_polish_executor:57823f04-4bd1-ce0c-26f6-341b3a915205",
            }
        }
        agent_state, config = agent.invoke(agent_state, config)

        output_result(f"translate paper success.")

        output_dict = agent.state_to_output(agent_state, config)
        for key, tmp_filename in output_dict.items():
            cos_filename = key

            local_helper.log(global_request_id, f"begin store result: {key}")
            data = local_helper.load(LocalStorageType.TMP, tmp_filename)
            cos_helper.store(CosStorageType.RESULT, global_user_id, global_ai_name,
                             cos_filename, data)
            local_helper.log(global_request_id, f"store cos file success: {cos_filename}")
            result = db_helper.create_result(
                global_user_id, global_ai_name, global_request_id, cos_filename, cos_filename,
            )
            local_helper.log(global_request_id, f"store result in db success: id={result.result_id}")

            output_result(f"store result success: {cos_filename}")

            local_path = local_helper.get_local_path(LocalStorageType.TMP, tmp_filename)
            safe_remove_local(tmp_root, local_path)

            output_result(f"remove local file success: {local_path}")
