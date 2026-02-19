from cliv1.command_manager import CommandManager
from cliv1.commands.agent_interview_analysis import AgentInterviewAnalysis
from cliv1.commands.agent_paper_translate import AgentPaperTranslate
from cliv1.commands.check_state import CheckState
from cliv1.commands.delete_cos_private import DeleteCosPrivate
from cliv1.commands.delete_cos_public import DeleteCosPublic
from cliv1.commands.download_archives import DownloadArchives
from cliv1.commands.download_results import DownloadResults
from cliv1.commands.list_archives import ListArchives
from cliv1.commands.list_cos_private import ListCosPrivate
from cliv1.commands.list_requestids import ListRequestIDs
from cliv1.commands.list_results import ListResults
from cliv1.commands.set_userid import SetUserID
from cliv1.commands.upload_cos_private import UploadCOSPrivate
from cliv1.commands.upload_cos_public import UploadCOSPublic


def command_manager_test():
    command_manager = CommandManager()
    command_manager.register(ListCosPrivate())
    command_manager.register(UploadCOSPrivate())
    command_manager.register(UploadCOSPublic())
    command_manager.register(SetUserID())
    command_manager.register(CheckState())
    command_manager.register(ListRequestIDs())
    command_manager.register(ListArchives())
    command_manager.register(ListResults())
    command_manager.register(DownloadArchives())
    command_manager.register(DownloadResults())
    command_manager.register(AgentPaperTranslate())
    command_manager.register(AgentInterviewAnalysis())
    command_manager.register(DeleteCosPrivate())
    command_manager.register(DeleteCosPublic())

    command_manager.loop()


def test():
    command_manager_test()


if __name__ == "__main__":
    test()
