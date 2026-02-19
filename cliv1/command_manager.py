import traceback

import pyfiglet

from cliv1.base_command import BaseCommand, output_result, CommandState


class CommandManager:
    def __init__(self):
        self.commands: list[BaseCommand] = list()
        self.state: CommandState = CommandState()

    def __is_path_overlap(self, cmd1: BaseCommand, cmd2: BaseCommand) -> bool:
        short_list = cmd1.path() if len(cmd1.path()) < len(cmd2.path()) else cmd2.path()
        long_list = cmd1.path() if len(cmd1.path()) >= len(cmd2.path()) else cmd2.path()
        for i in range(len(short_list)):
            if short_list[i] != long_list[i]:
                return False
        return True

    def __is_type_overlap(self, cmd1: BaseCommand, cmd2: BaseCommand) -> bool:
        return cmd1.__class__ == cmd2.__class__

    def register(self, cmd: BaseCommand) -> None:
        for c in self.commands:
            if self.__is_path_overlap(cmd, c):
                raise ValueError(f"Command path {cmd.path()} overlaps with existing command {c.path()}")
            if self.__is_type_overlap(cmd, c):
                raise ValueError(
                    f"Command type {cmd.__class__.__name__} overlaps with existing command {c.__class__.__name__}")
        self.commands.append(cmd)

    def distribute(self, cmds: list[str]) -> None:
        if cmds[0] == "help":
            if len(cmds) == 1:
                sorted_commands = sorted(self.commands, key=lambda c: c.path())
                max_path_len = max(len(' '.join(c.path())) for c in sorted_commands) if sorted_commands else 0

                print("Available commands:")
                print("-" * (max_path_len + 50))
                for c in sorted_commands:
                    path_str = ' '.join(c.path())
                    print(f"{path_str:<{max_path_len}}  {c.description()}")
                print("-" * (max_path_len + 50))
                return
            else:
                help_target = cmds[1:]
                for c in self.commands:
                    match, _ = c.match(help_target)
                    if match:
                        print(f"Command: {' '.join(c.path())}")
                        print(f"Usage: {c.usage()}")
                        print(f"Description: {c.description()}")
                        return

                print(f"Command not found: {' '.join(help_target)}")
                return
        elif cmds[0] == "exit" and len(cmds) == 1:
            print("Exiting...")
            return
        elif cmds[0] == "cls" and len(cmds) == 1:
            self.__clear_screen()
            return
        else:
            for c in self.commands:
                match, args = c.match(cmds)
                if match:
                    c.execute(args, self.state)
                    return
            print(f"Unknown command: {' '.join(cmds)}")
            self.__print_basic_help()

    def __clear_screen(self):
        print("\033[H\033[J", end="")

    def __print_basic_help(self):
        help_info = """------------------------------------------------------------------------------
use 'help' to print the available commands,
use 'help <command> ' to print the usage and description of the command.
use 'exit' to exit the program.
use 'cls' to clear the screen.
------------------------------------------------------------------------------"""
        print(help_info)

    def __print_logo(self):
        logo = pyfiglet.figlet_format("AIPACK-CLI", font="slant")
        print(logo)
        print("AIPACK-CLI Version 1.0.0, Updated At 2026-01-12")

    def loop(self):
        self.__clear_screen()
        self.__print_logo()
        self.__print_basic_help()
        while True:
            print(">>> ", end="")
            cmdstr = input()
            cmdlist = cmdstr.strip().split(' ')
            cmds = list()
            for c in cmdlist:
                if c != '':
                    cmds.append(c)

            if len(cmds) == 0:
                continue
            elif cmds[0] == "exit":
                output_result("Exiting...")
                return

            try:
                self.distribute(cmds)
            except Exception as e:
                output_result(f"Error: {e}")
                traceback.print_exc()
