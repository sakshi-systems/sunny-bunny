"""Broker-shaped results: the shared form the engine yields and the output adapter serialises."""

from .results import AddOnResult as AddOnResult
from .results import CorrectionResult as CorrectionResult
from .results import DealStateView as DealStateView
from .results import EntryCancelResult as EntryCancelResult
from .results import EntryResendResult as EntryResendResult
from .results import EntryResult as EntryResult
from .results import ExitResult as ExitResult
from .results import LevelView as LevelView
from .results import NoSignalResult as NoSignalResult
from .results import PositionReportedResult as PositionReportedResult
from .results import Result as Result
from .results import ShareView as ShareView
from .results import StopChangeResult as StopChangeResult
from .results import StopChangeView as StopChangeView
from .results import StopKindView as StopKindView
from .results import TakeChangeResult as TakeChangeResult
from .results import TakeView as TakeView
from .results import UnprocessedResult as UnprocessedResult
from .results import Wire as Wire
from .results import share_of_size as share_of_size
