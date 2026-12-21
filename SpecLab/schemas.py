"""Structured outputs produced by SpecLab: the PRD and the technical document.

Nested classes describe their items. Every field is required; Pydantic validates
types, not whether the generated content is correct.
"""

from pydantic import BaseModel


class PRD(BaseModel):
    """Product requirements document."""

    class UseCase(BaseModel):
        id: str
        name: str
        actor: str
        description: str

    class UserStory(BaseModel):
        id: str
        title: str
        use_case_id: str
        statement: str
        acceptance_criteria: list[str]

    introduction: str
    goals: list[str]
    use_cases: list[UseCase]
    user_stories: list[UserStory]


class TechnicalDocument(BaseModel):
    """Technologies and development guidelines proposed for the product."""

    class Technology(BaseModel):
        name: str
        role: str
        rationale: str
        status: str  # «confirmada», «propuesta» or «pendiente»

    class Source(BaseModel):
        path: str
        usage: str

    context_and_constraints: str
    technologies: list[Technology]
    architecture: str
    development_guidelines: list[str]
    sources: list[Source]
    open_decisions: list[str]
