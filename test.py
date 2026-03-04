import json
from typing import NamedTuple

from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel

from ai.agents.asr_agent.state.asr_state import ASRInputState
from ai.agents.base_agent import BaseContext, RunnableConfigConfigurable
from ai.agents.interview_analysis_agent.const import INTERVIEW_ANALYSIS_STATE_VERSION
from ai.agents.interview_analysis_agent.interview_analysis_agent import InterviewAnalysisAgent
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisInputState
from utils.utils import get_uuid, SmartEncoder


class A(NamedTuple):
    a: str
    b: int

if __name__ == "__main__":
    agent = InterviewAnalysisAgent()
    request_id = get_uuid()

    # state = InterviewAnalysisInputState(
    #     record_cos_id=123
    # )
    # context = BaseContext(
    #     root=request_id,
    #     parent=request_id,
    #     request_id=request_id,
    #     user_id=1,
    #     ai_name=agent.name(),
    #     state_version=INTERVIEW_ANALYSIS_STATE_VERSION,
    # )
    # configurable = RunnableConfigConfigurable(
    #     thread_id=request_id,
    # )
    # config = RunnableConfig()

    # output_state, context, config, configurable = agent.invoke(
    #     state, context, config, configurable,
    # )
    # print(output_state)

    configurable = RunnableConfigConfigurable(
        thread_id="ff8e1bc4c90141b29fad9cc3e148269a",
        checkpoint_id="1f117288-ffb6-664b-8005-331a84ca775f",
    )
    snapshot = agent.state(
        configurable,
    )

    with open("snapshot.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(snapshot._asdict(), cls=SmartEncoder, ensure_ascii=False, indent=2))