from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ExerciseType = Literal[
    "multiple_choice",
    "fill_blank",
    "order_words",
    "translate",
    "identify_error",
    "matching",
    "drag_drop",
]


class GeneratedMatchingPair(BaseModel):
    left: str = Field(min_length=1, max_length=80)
    right: str = Field(min_length=1, max_length=80)


class GeneratedExercise(BaseModel):
    type: ExerciseType
    question: str = Field(min_length=3, max_length=600)
    options: list[str] | None = None
    pairs: list[GeneratedMatchingPair] | None = None
    correctAnswer: str | list[str] | dict[str, str]
    acceptAnswers: list[str] | None = None
    explanation: str = Field(min_length=3, max_length=800)
    topic: str | None = Field(default=None, max_length=80)
    difficulty: Literal["easy", "medium", "hard"] = "medium"

    @field_validator("options")
    @classmethod
    def _clean_options(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned: list[str] = []
        for item in value:
            text = str(item).strip()
            if text and text not in cleaned:
                cleaned.append(text)
        return cleaned

    @model_validator(mode="after")
    def _validate_by_type(self) -> GeneratedExercise:
        if self.type in {"multiple_choice", "identify_error"}:
            if not self.options or len(self.options) < 2:
                raise ValueError("options deve conter ao menos 2 alternativas")
            if not isinstance(self.correctAnswer, str):
                raise ValueError("correctAnswer deve ser texto")
            match = next(
                (opt for opt in self.options if opt.strip().lower() == self.correctAnswer.strip().lower()),
                None,
            )
            if match is None:
                raise ValueError("correctAnswer deve ser uma das alternativas")
            self.correctAnswer = match
        elif self.type in {"fill_blank", "translate", "drag_drop"}:
            if not isinstance(self.correctAnswer, str) or not self.correctAnswer.strip():
                raise ValueError("correctAnswer deve ser texto não vazio")
            if self.type == "drag_drop" and (not self.options or len(self.options) < 2):
                raise ValueError("drag_drop exige options (banco de palavras)")
        elif self.type == "order_words":
            if not isinstance(self.correctAnswer, list) or len(self.correctAnswer) < 2:
                raise ValueError("order_words exige correctAnswer como lista de palavras")
            if not self.options or len(self.options) < 2:
                raise ValueError("order_words exige options embaralhadas")
        elif self.type == "matching":
            if not self.pairs or len(self.pairs) < 2:
                raise ValueError("matching exige ao menos 2 pares")
            expected = {pair.left: pair.right for pair in self.pairs}
            if not isinstance(self.correctAnswer, dict) or set(self.correctAnswer.keys()) != set(
                expected.keys()
            ):
                raise ValueError("correctAnswer de matching deve mapear cada left para seu right")
            for left, right in expected.items():
                if str(self.correctAnswer[left]).strip().lower() != right.strip().lower():
                    raise ValueError("correctAnswer de matching não confere com pairs")
            self.correctAnswer = expected
        return self


class ExerciseListResponse(BaseModel):
    exercises: list[GeneratedExercise] = Field(min_length=1, max_length=10)


class GrammarError(BaseModel):
    original: str = ""
    correction: str = ""
    explanation: str = ""


class ConversationEvaluation(BaseModel):
    grammarScore: int = Field(ge=0, le=100)
    vocabularyScore: int = Field(ge=0, le=100)
    sentenceConstructionScore: int = Field(ge=0, le=100)
    communicationScore: int = Field(ge=0, le=100)
    overallScore: int = Field(ge=0, le=100)
    cefrEstimate: str = "A1"
    strengths: list[str] = Field(default_factory=list)
    grammarErrors: list[GrammarError] = Field(default_factory=list)
    communicationIssues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    summary: str = ""


class WritingCorrection(BaseModel):
    original: str = ""
    suggestion: str = ""
    explanation: str = ""
    category: Literal["grammar", "vocabulary", "spelling", "structure", "clarity"] = "grammar"


class WritingEvaluation(BaseModel):
    grammarScore: int = Field(ge=0, le=100)
    vocabularyScore: int = Field(ge=0, le=100)
    spellingScore: int = Field(ge=0, le=100)
    structureScore: int = Field(ge=0, le=100)
    clarityScore: int = Field(ge=0, le=100)
    overallScore: int = Field(ge=0, le=100)
    correctedText: str = ""
    corrections: list[WritingCorrection] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    summary: str = ""


class GlossaryEntry(BaseModel):
    word: str
    translation: str
    definition: str | None = None


class AdaptedReading(BaseModel):
    title: str
    paragraphs: list[str] = Field(min_length=1)
    glossary: list[GlossaryEntry] = Field(default_factory=list)
    summary: str | None = None


def exercise_list_from_json(data: Any) -> ExerciseListResponse:
    if isinstance(data, dict) and "exercises" in data:
        return ExerciseListResponse.model_validate(data)
    if isinstance(data, list):
        return ExerciseListResponse.model_validate({"exercises": data})
    raise ValueError("Formato de exercícios inválido")
