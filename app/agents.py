from google.adk.agents import LlmAgent
from .schemas import ContextAnalysis, OptionsAnalysis, ADR, Review

def build_agents(model):
    analyst = LlmAgent(
        name="context_analyst",
        model=model,
        instruction="Проаналізуй запит: {request}. Визнач контекст, 1-8 вимог та до 8 обмежень.",
        output_schema=ContextAnalysis,
        output_key="context_analysis"
    )

    expert = LlmAgent(
        name="options_expert",
        model=model,
        instruction="Запропонуй 2-4 альтернативи для запиту: {request}. Визнач 1-5 переваг і недоліків кожної.",
        output_schema=OptionsAnalysis,
        output_key="options_analysis"
    )

    writer = LlmAgent(
        name="adr_writer",
        model=model,
        instruction=(
            "Створи ADR українською. Запит: {request}. "
            "Контекст: {context_analysis}. "
            "Альтернативи: {options_analysis}. "
            "Рецензія: {review?}. "
            "Помилки: {validation_errors?}. "
            "Врахуй зауваження. Наведи 2-4 альтернативи і 2-8 наслідків."
        ),
        output_schema=ADR,
        output_key="adr"
    )

    critic = LlmAgent(
        name="adr_critic",
        model=model,
        instruction=(
            "Перевір ADR: {adr}. Початковий запит: {request}. "
            "Оціни повноту та обґрунтованість від 0 до 10. "
            "Схвали, якщо оцінка не менша за 8 і немає суттєвих недоліків. "
            "Надай зауваження українською."
        ),
        output_schema=Review,
        output_key="review"
    )

    return analyst, expert, writer, critic
