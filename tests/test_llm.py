import pytest

from locawise.llm import create_strategy, GeminiLLMStrategy, OpenAiLLMStrategy


@pytest.fixture(autouse=True)
def vertex_environment(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    monkeypatch.setenv('GOOGLE_CLOUD_PROJECT', 'test-project')


@pytest.fixture
def openai_environment(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')


def dump_config(strategy: GeminiLLMStrategy) -> dict:
    return strategy._create_config('system prompt').model_dump(exclude_none=True, mode='json')


@pytest.mark.parametrize('model, expected_model', [
    ('gemini-2.0-flash', 'gemini-2.0-flash'),
    ('gemini-2.5-pro', 'gemini-2.5-pro'),
    ('publishers/google/models/gemini-2.5-flash', 'publishers/google/models/gemini-2.5-flash'),
    ('gemini-flash-latest', 'gemini-flash-latest'),
    ('projects/p/locations/l/endpoints/3', 'projects/p/locations/l/endpoints/3'),
    ('projects/gemini-3-app/locations/l/publishers/google/models/gemini-2.5-flash',
     'projects/gemini-3-app/locations/l/publishers/google/models/gemini-2.5-flash'),
])
def test_create_strategy_keeps_temperature_for_models_before_gemini_3(model, expected_model):
    strategy = create_strategy(model=model, location=None)

    assert type(strategy) is GeminiLLMStrategy
    assert strategy.model == expected_model
    assert strategy.location == 'europe-west1'
    config = dump_config(strategy)
    assert config['temperature'] == 0
    assert 'thinking_config' not in config


@pytest.mark.parametrize('model, expected_model', [
    (None, 'gemini-3.5-flash-lite'),
    ('gemini-3-flash-preview', 'gemini-3-flash-preview'),
    ('gemini-3.1-pro-preview', 'gemini-3.1-pro-preview'),
    ('gemini-3.5-flash', 'gemini-3.5-flash'),
    ('gemini-4-argon', 'gemini-4-argon'),
    ('gemini-10-flash', 'gemini-10-flash'),
    ('publishers/google/models/gemini-3.5-flash', 'publishers/google/models/gemini-3.5-flash'),
])
def test_create_strategy_uses_low_reasoning_without_temperature_from_gemini_3(model, expected_model):
    strategy = create_strategy(model=model, location=None)

    assert type(strategy) is GeminiLLMStrategy
    assert strategy.model == expected_model
    assert strategy.location == 'global'
    config = dump_config(strategy)
    assert config['thinking_config'] == {'thinking_level': 'LOW'}
    assert 'temperature' not in config


@pytest.mark.parametrize('reasoning_level, expected', [
    ('minimal', 'MINIMAL'),
    ('low', 'LOW'),
    ('medium', 'MEDIUM'),
    ('high', 'HIGH'),
])
def test_create_strategy_applies_user_reasoning_level_and_location(reasoning_level, expected):
    strategy = create_strategy(model='gemini-3.5-flash', location='eu', reasoning_level=reasoning_level)

    assert strategy.location == 'eu'
    assert dump_config(strategy)['thinking_config'] == {'thinking_level': expected}


@pytest.mark.parametrize('model, expected_model', [
    ('gpt-3.5-turbo', 'gpt-3.5-turbo'),
    ('gpt-35-turbo', 'gpt-35-turbo'),
    ('gpt-4o', 'gpt-4o'),
    ('ft:gpt-4.1-mini:org::id', 'ft:gpt-4.1-mini:org::id'),
    ('gpt-5.2-2025-12-11', 'gpt-5.2-2025-12-11'),
    ('gpt-5.4-mini', 'gpt-5.4-mini'),
    ('gpt-5.1', 'gpt-5.1'),
    ('gpt-5', 'gpt-5'),
    ('gpt-5-mini', 'gpt-5-mini'),
    ('gpt-5-nano', 'gpt-5-nano'),
    ('gpt-5-mini-2025-08-07', 'gpt-5-mini-2025-08-07'),
])
def test_create_strategy_keeps_temperature_for_openai_models_not_reasoning_by_default(openai_environment, model,
                                                                                      expected_model):
    strategy = create_strategy(model=model, location=None)

    assert type(strategy) is OpenAiLLMStrategy
    assert strategy.model == expected_model
    assert strategy._create_config('system prompt') == {'temperature': 0, 'instructions': 'system prompt'}


@pytest.mark.parametrize('model, expected_model', [
    (None, 'gpt-6.1-terra'),
    ('gpt-5.5', 'gpt-5.5'),
    ('gpt-6-astra', 'gpt-6-astra'),
    ('gpt-6-sol', 'gpt-6-sol'),
    ('gpt-6-luna', 'gpt-6-luna'),
    ('gpt-6.1-sol', 'gpt-6.1-sol'),
    ('gpt-6.1-terra', 'gpt-6.1-terra'),
    ('openai/gpt-6.1-sol', 'openai/gpt-6.1-sol'),
    ('openai/gpt-6.1-terra', 'openai/gpt-6.1-terra'),
])
def test_create_strategy_uses_low_reasoning_without_temperature_for_openai_reasoning_models(openai_environment, model,
                                                                                          expected_model):
    strategy = create_strategy(model=model, location=None)

    assert type(strategy) is OpenAiLLMStrategy
    assert strategy.model == expected_model
    assert strategy._create_config('system prompt') == {'reasoning': {'effort': 'low'},
                                                        'instructions': 'system prompt'}


@pytest.mark.parametrize('model, reasoning_level', [
    ('gpt-5.1', 'medium'),
    ('gpt-5.4', 'none'),
    ('gpt-6-luna', 'max'),
])
def test_create_strategy_applies_user_reasoning_level_for_openai(openai_environment, model, reasoning_level):
    strategy = create_strategy(model=model, location=None, reasoning_level=reasoning_level)

    assert strategy._create_config('system prompt') == {'reasoning': {'effort': reasoning_level},
                                                        'instructions': 'system prompt'}


def test_create_strategy_prefers_openai_when_api_key_is_set(openai_environment):
    strategy = create_strategy(model='gemini-3.5-flash', location=None)

    assert type(strategy) is OpenAiLLMStrategy
