from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState


class SetUserID(BaseCommand):
    def path(self) -> list[str]:
        return ["set", "userid"]

    def usage(self) -> str:
        return "set userid <userid>"

    def description(self) -> str:
        return "Set the user ID for the current session"

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 1:
            output_result("Usage: set userid <userid>")
            return
        userid = int(args[0])
        state["userid"] = userid
        output_result(f"Set user ID to {userid}")
