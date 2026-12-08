import queue
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from communication.communication_context import CommunicationContext
from communication.execution_state import ExecutionState
from communication.planning_state import PlanningState
from communication.session_state import PhaseRecoveryRequired
from strAItegize_common.communication.message_model import MessageModel
from strAItegize_common.communication.message_types import MessageType
from strAItegize_common.communication.session_phases import SessionPhase
from user_interface.graphic_interface.graphic_interface import GraphicInterface
from user_interface.ui_context import UIContext
from user_interface.tile_data import TileData


class TestOrderSubmission(unittest.TestCase):
    def test_rejected_orders_leave_client_in_planning(self):
        context = Mock()
        context.current_round = 1
        context.get_next_message.return_value = MessageModel(
            phase=SessionPhase.PlanningPhase,
            round_idx=1,
            msg_type=MessageType.Error,
            payload={"desc": "Invalid movement", "details": ""},
        )
        state = PlanningState(context=context)

        with self.assertRaisesRegex(RuntimeError, "Invalid movement"):
            state.handle_submit_orders([])

        context.transition_to.assert_not_called()


class TestPhaseRecovery(unittest.TestCase):
    def test_resynchronization_preserves_resent_phase_message(self):
        context = object.__new__(CommunicationContext)
        context.current_round = 0
        context.pending_phase_messages = []
        context.inbox = queue.Queue()
        context.state = ExecutionState(context=context)
        context.simulation_socket = None

        context.inbox.put(
            MessageModel(
                phase=SessionPhase.ExecutionPHase,
                round_idx=2,
                msg_type=MessageType.StateUpdate,
                payload={"expected_phase": SessionPhase.PlanningPhase},
            )
        )
        context.inbox.put(
            MessageModel(
                phase=SessionPhase.PlanningPhase,
                round_idx=2,
                msg_type=MessageType.StartRound,
                payload={"current_round": 2},
            )
        )
        context.inbox.put(
            MessageModel(
                phase=SessionPhase.PlanningPhase,
                round_idx=2,
                msg_type=MessageType.ToolResponse,
                payload={},
            )
        )

        with self.assertRaises(PhaseRecoveryRequired) as recovery:
            context.get_next_message(
                timeout=0.1,
                expected_types={MessageType.ToolResponse},
            )
        recovered_round = context.get_next_message(
            timeout=0.1,
            expected_types={MessageType.StartRound},
        )

        self.assertEqual(recovery.exception.message.msg_type, MessageType.StartRound)
        self.assertEqual(recovered_round.payload["current_round"], 2)
        self.assertIsInstance(context.state, PlanningState)


class TestMovementRange(unittest.TestCase):
    def test_blocked_straight_path_requires_a_longer_route(self):
        interface = GraphicInterface.__new__(GraphicInterface)
        source = (0, 0, 0)
        target = (2, 0, -2)
        coordinates = {
            source: None,
            target: None,
            (1, 0, -1): "blocker",
            (0, 1, -1): None,
            (1, 1, -2): None,
        }
        interface.ui_context = SimpleNamespace(
            tiles={
                coord: TileData(q=coord[0], r=coord[1], s=coord[2], unit=unit_id, region="region")
                for coord, unit_id in coordinates.items()
            }
        )
        unit = SimpleNamespace(unit_id="friendly", tile=source, movement=2)

        self.assertNotIn(target, interface._get_reachable_tiles(unit))
        unit.movement = 3
        self.assertIn(target, interface._get_reachable_tiles(unit))

    def test_empty_tile_sentinel_is_normalized(self):
        context = UIContext(user_interface=Mock())
        context.set_tiles_data(
            tiles_data={"0,0,0": {"unit": "Empty", "region": "region"}}
        )

        self.assertIsNone(context.tiles[(0, 0, 0)].unit)


if __name__ == "__main__":
    unittest.main()
