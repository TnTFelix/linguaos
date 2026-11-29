"""Deterministic State Machine for IELTS Speaking Examiner Mode (§3.2d)."""

from enum import StrEnum


class ExaminerPhase(StrEnum):
    INTRO = "intro"
    PART_1_INTERVIEW = "part_1_interview"
    PART_2_PREP_1MIN = "part_2_prep_1min"
    PART_2_LONG_TURN_2MIN = "part_2_long_turn_2min"
    PART_3_DISCUSSION = "part_3_discussion"
    COMPLETED = "completed"


PHASE_MAX_SECONDS: dict[ExaminerPhase, int] = {
    ExaminerPhase.INTRO: 30,
    ExaminerPhase.PART_1_INTERVIEW: 270,
    ExaminerPhase.PART_2_PREP_1MIN: 60,
    ExaminerPhase.PART_2_LONG_TURN_2MIN: 120,
    ExaminerPhase.PART_3_DISCUSSION: 270,
    ExaminerPhase.COMPLETED: 0,
}
