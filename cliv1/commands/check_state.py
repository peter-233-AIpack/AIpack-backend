import json
from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState


class CheckState(BaseCommand):
    def path(self) -> list[str]:
        return ["state"]

    def usage(self) -> str:
        return "state"

    def description(self) -> str:
        return "Check the current state"

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 0:
            output_result("Usage: state")
            return
        output_result(json.dumps(state, ensure_ascii=False, indent=2))
