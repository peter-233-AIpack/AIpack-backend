from abc import ABC, abstractmethod
from typing import Any, TypedDict


class CommandState(TypedDict):
    userid: int

class BaseCommand(ABC):
    def match(self, cmds: list[str]) -> tuple[bool, list[str]]:
        """
        Return a tuple of (bool, list[str]).
        The bool indicates whether the command matches the given command string.
        The list[str] is the arguments of the command.
        """
        if len(cmds) < len(self.path()):
            return False, []

        for i in range(len(self.path())):
            if self.path()[i] != cmds[i]:
                return False, []

        return True, cmds[len(self.path()):]

    @abstractmethod
    def usage(self) -> str:
        pass

    @abstractmethod
    def description(self) -> str:
        pass

    @abstractmethod
    def path(self) -> list[str]:
        pass

    @abstractmethod
    def execute(self, args: list[str], state: CommandState) -> None:
        pass


def output_result(result: Any) -> None:
    print(result)
