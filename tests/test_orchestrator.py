from agents.orchestrator.state import PipelineState, PipelineStage, LoopAction
from agents.orchestrator.loop_resolver import LoopResolver


def test_loop_back_to_developer():
    state = PipelineState()
    state.current_stage = PipelineStage.REVIEWER
    result = LoopResolver.resolve(state, LoopAction.RETURN_TO_DEVELOPER, "fix lint errors")
    assert result == PipelineStage.DEVELOPER
    assert state.loop_count == 1


def test_loop_back_to_architect():
    state = PipelineState()
    state.current_stage = PipelineStage.REVIEWER
    result = LoopResolver.resolve(state, LoopAction.RETURN_TO_ARCHITECT, "bad architecture")
    assert result == PipelineStage.ARCHITECT
    assert state.loop_count == 1


def test_approve_advances():
    state = PipelineState()
    state.current_stage = PipelineStage.REVIEWER
    result = LoopResolver.resolve(state, LoopAction.APPROVE, "passed")
    assert result == PipelineStage.WRITER


def test_max_loops_exceeded():
    state = PipelineState(max_loops=2)
    state.current_stage = PipelineStage.REVIEWER
    r1 = LoopResolver.resolve(state, LoopAction.RETURN_TO_DEVELOPER, "fix 1")
    assert r1 == PipelineStage.DEVELOPER
    r2 = LoopResolver.resolve(state, LoopAction.RETURN_TO_DEVELOPER, "fix 2")
    assert r2 == PipelineStage.DEVELOPER
    r3 = LoopResolver.resolve(state, LoopAction.RETURN_TO_DEVELOPER, "fix 3")
    assert r3 is None
    assert state.should_abort()


def test_advance_sequence():
    state = PipelineState()
    for stage in PipelineStage:
        if stage == PipelineStage.DONE:
            break
        state.current_stage = stage
        result = LoopResolver.resolve(state, LoopAction.APPROVE, "approved")
        if stage != PipelineStage.REVIEWER:
            assert result == list(PipelineStage)[list(PipelineStage).index(stage) + 1]
