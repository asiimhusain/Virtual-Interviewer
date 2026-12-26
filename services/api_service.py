# This code is written by - Asim Husain
import os
import requests
import random
import re
import json
import math
from collections import defaultdict
from functools import lru_cache
from threading import Lock
from textblob import TextBlob

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
QUESTION_DATA_DIR = os.path.join(BASE_DIR, 'data')
QUESTIONS_DATASET_PATH = os.path.join(QUESTION_DATA_DIR, 'questions.json')

_QUESTIONS_CACHE = {
    'mtime': None,
    'questions': None,
}

ALLOWED_ROLES = [
    "General Interview",
    "Behavioral Round",
    "HR Round",
    "Mobile App Dev",
    "Cloud Engineer",
    "ML Engineer",
    "AI Engineer",
    "Full Stack Dev",
    "Software Engineer",
    "Data Engineer",
    "Business Analyst",
    "Data Analyst",
    "UI/UX Designer",
    "Product Designer",
    "QA Engineer",
    "Network Engineer",
    "IoT Engineer",
    "Sales Engineer",
    "Game Developer",
    "Blockchain Developer",
]

def format_code_blocks(text):
    """
    Ensure code blocks are properly formatted with consistent indentation
    """
    if not text:
        return text
    
    def fix_code_indentation(match):
        language = match.group(1) or ''
        code_content = match.group(2)
        
        # Clean up the code content - preserve proper indentation
        lines = code_content.split('\n')
        cleaned_lines = []
        
        for line in lines:
            cleaned_line = line.rstrip()
            if cleaned_line:
                cleaned_lines.append(cleaned_line)
        
        # Rejoin with proper newlines
        cleaned_code = '\n'.join(cleaned_lines)
        return f'```{language}\n{cleaned_code}\n```'
    
    # Process code blocks
    formatted = re.sub(
        r'```(\w+)?\n([\s\S]*?)```', 
        fix_code_indentation, 
        text
    )
    
    return formatted


def _load_question_dataset():
    """Load and cache question dataset from disk with mtime invalidation."""
    global _QUESTIONS_CACHE
    try:
        stat = os.stat(QUESTIONS_DATASET_PATH)
        mtime = stat.st_mtime
    except FileNotFoundError:
        _QUESTIONS_CACHE['mtime'] = None
        _QUESTIONS_CACHE['questions'] = []
        return []

    if _QUESTIONS_CACHE['questions'] is not None and _QUESTIONS_CACHE['mtime'] == mtime:
        return _QUESTIONS_CACHE['questions']

    try:
        with open(QUESTIONS_DATASET_PATH, 'r', encoding='utf-8') as dataset_file:
            payload = json.load(dataset_file)
    except (json.JSONDecodeError, OSError):
        _QUESTIONS_CACHE['mtime'] = mtime
        _QUESTIONS_CACHE['questions'] = []
        return []

    questions = payload if isinstance(payload, list) else []
    _QUESTIONS_CACHE['mtime'] = mtime
    _QUESTIONS_CACHE['questions'] = questions
    return questions


def _normalize_question_key(question_text, *, options=None, role=None, difficulty=None):
    """Create a normalized key for deduping questions across sources."""
    base = re.sub(r'\s+', ' ', str(question_text or '').strip().lower())
    parts = [base] if base else []

    if options:
        normalized_options = [
            re.sub(r'\s+', ' ', str(opt or '').strip().lower())
            for opt in options
            if opt is not None
        ]
        normalized_options = [opt for opt in normalized_options if opt]
        if normalized_options:
            parts.append('opts:' + '|'.join(sorted(normalized_options)))

    if role:
        role_value = str(role).strip().lower()
        if role_value:
            parts.append(f'role:{role_value}')

    if difficulty:
        diff_value = str(difficulty).strip().lower()
        if diff_value:
            parts.append(f'diff:{diff_value}')

    if not parts:
        return None
    return '||'.join(parts)

def _normalize_role_filter(role):
    if not role:
        return None
    role_text = str(role).strip()
    if not role_text:
        return None
    if role_text.lower() == 'general interview':
        return None
    for allowed in ALLOWED_ROLES:
        if allowed.lower() == role_text.lower():
            return allowed
    return None


def _normalize_difficulty_filter(difficulty):
    if not difficulty:
        return None
    diff_text = str(difficulty).strip().title()
    if diff_text in {'Easy', 'Medium', 'Hard'}:
        return diff_text
    return None


def get_random_quiz_questions(role=None, difficulty=None, limit=None):
    dataset = _load_question_dataset()
    if not dataset:
        return [], 0

    role_filter = _normalize_role_filter(role)
    difficulty_filter = _normalize_difficulty_filter(difficulty)

    seen_keys = set()
    filtered = []

    for item in dataset:
        if not isinstance(item, dict):
            continue

        item_role = str(item.get('role') or '').strip()
        item_difficulty = str(item.get('difficulty') or '').strip().title()

        if role_filter is not None and item_role != role_filter:
            continue

        if difficulty_filter is not None and item_difficulty != difficulty_filter:
            continue

        key = _normalize_question_key(
            item.get('question'),
            options=item.get('options') if isinstance(item.get('options'), list) else None,
            role=item_role,
            difficulty=item_difficulty,
        )
        if not key or key in seen_keys:
            continue

        seen_keys.add(key)
        filtered.append(item)

    available = len(filtered)
    if available <= 1:
        return filtered[:limit] if isinstance(limit, int) and limit and limit > 0 else filtered, available

    random.shuffle(filtered)

    if isinstance(limit, int) and limit > 0:
        filtered = filtered[:limit]

    return filtered, available


@lru_cache(maxsize=1)
def _load_interview_bank():
    """Index the interview data independently of the multiple-choice dataset."""
    path = os.path.join(QUESTION_DATA_DIR, 'ai_questions.json')
    with open(path, encoding='utf-8') as file:
        rows = json.load(file)

    pools = defaultdict(list)
    references = {}
    for row in rows:
        question = row['question']
        key = (row['role'], row['difficulty'])
        pools[key].append(question)
        references[(*key, question)] = row['correct_answer']
    return pools, references


_interview_draw_lock = Lock()
_interview_remaining = {}
_interview_last_draw = {}


def fetch_unique_interview_questions(count, role, difficulty):
    """Draw without replacement for the role and difficulty on this process."""
    if count < 1:
        return []
    role = role if role in ALLOWED_ROLES else 'General Interview'
    difficulty = (difficulty or 'Easy').title()
    if difficulty not in {'Easy', 'Medium', 'Hard'}:
        difficulty = 'Easy'

    key = (role, difficulty)
    pools, _ = _load_interview_bank()
    pool = pools[key]
    count = min(count, len(pool))

    with _interview_draw_lock:
        remaining = _interview_remaining.get(key, []).copy()
        last_draw = _interview_last_draw.get(key, set())
        selected = []
        selected_scenarios = set()
        if not remaining:
            remaining = random.sample(pool, len(pool))

        while len(selected) < count:
            if not remaining:
                selected_set = set(selected)
                remaining = [question for question in pool if question not in selected_set]
                random.shuffle(remaining)
            # Prefer different scenarios within one interview when possible.
            index = min(
                range(len(remaining)),
                key=lambda i: (
                    remaining[i] in last_draw,
                    remaining[i].split('. ', 1)[0] in selected_scenarios,
                ),
            )
            question = remaining.pop(index)
            selected.append(question)
            selected_scenarios.add(question.split('. ', 1)[0])
        _interview_remaining[key] = remaining
        _interview_last_draw[key] = set(selected)

    return selected


def _get_interview_reference(question, role, difficulty):
    _, references = _load_interview_bank()
    return references.get((role, difficulty, question), 'Not available')


# Analyze Tone Function 
def analyze_tone(text):
    blob = TextBlob(text)
    result = blob.sentiment.polarity

    lower_text = text.lower()

    # Check for weak/no answer phrases
    weak_phrases = [
        "pata nahi", "nahi pata", "nahi aata", "idk", "i don't know", "no idea",
        "skip", "pass", "not sure", "can't say", "don't know", "mujhe nahi pata",
        "kya bolu", "kaise bataun", "bhool gaya", "yaad nahi", "confused", "sorry",
        "nahi", "zero knowledge"
    ]

    is_weak = any(phrase in lower_text for phrase in weak_phrases) or len(text.strip()) < 5

    if is_weak:
        return {
            "score": "0%",
            "tone": "Missing or Weak",
            "feedback": "You didn't provide a valid answer. Please try to attempt every question seriously.",
        }
    
    # Calculate accuracy % based on sentiment score
    score_percent = 0
    if result > 0.3:
        score_percent = 90
    elif result > 0.1:
        score_percent = 70
    elif result >= 0.05:
        score_percent = 50
    elif result >= 0:
        score_percent = 30
    elif result > -0.2:
        score_percent = 10
    else:
        score_percent = 0

    # Tone & Feedback
    tone = ""
    feedback = ""

    if result > 0.3:
        tone = "Confident & Positive"
        feedback = "Excellent tone! You sound sure and enthusiastic."
    elif result >= 0.1:
        tone = "Neutral"
        feedback = "Good effort. Try including specific examples."
    elif result >= -0.1:
        tone = "Slightly Nervous"
        feedback = "Answer is okay, but could use more clarity and confidence."
    else:
        tone = "Negative or Weak"
        feedback = "Try to avoid uncertainty or negative language."

    return {
        "score": f"{score_percent}%",
        "tone": tone,
        "feedback": feedback,
    }

# Evaluate Answer Function 
def evaluate_answer(question, answer, difficulty='Easy', role='General Interview'):
    answer = str(answer or '').strip()
    reference = _get_interview_reference(question, role, difficulty)
    api_key = os.getenv("OPENROUTER_EVALUATION_API_KEY", "").strip()
    backup_key = os.getenv("OPENROUTER_EVALUATION_API_KEY2", "").strip()
    if not (api_key or backup_key):
        return {
            "score": None,
            "tone": "Not assessed",
            "feedback": "AI analysis is unavailable because the OpenRouter evaluation key is missing.",
            "expected_answer": reference,
        }

    question_lower = question.lower()
    is_code_output_question = ('```' in question or question_lower.startswith(('what will', 'what is the bug'))) and any(
        phrase in question_lower for phrase in ('output', 'what will', 'bug', 'behavior', 'print')
    )
    is_programming_question = not is_code_output_question and any(
        phrase in question_lower for phrase in ('write a function', 'implement', 'write code', 'create a program')
    )
    
    if is_programming_question:
        prompt = f'''
You are a technical interview evaluator. The candidate was asked to WRITE CODE to solve a programming problem.

PROBLEM: """{question}"""

CANDIDATE'S CODE SOLUTION: """{answer}"""

Evaluate this code solution based on:
1. Correctness - Does it solve the problem correctly?
2. Code quality - Is it clean, readable, and well-structured?
3. Efficiency - Is it reasonably efficient?
4. Edge cases - Does it handle edge cases properly?

The candidate can use any programming language.

Return this JSON format ONLY:

{{
  "score": number from 0 to 100,
  "tone": "short tone summary about code quality",
  "feedback": "specific technical feedback about the code solution",
  "expected_answer": "a model solution in a common programming language"
}}

Be constructive and focus on helping the candidate improve.'''
    elif is_code_output_question:
        prompt = f'''
You are a technical interview evaluator. The candidate was asked to ANALYZE CODE and predict output/behavior.

QUESTION: """{question}"""

CANDIDATE'S ANSWER: """{answer}"""

Evaluate their understanding of the code:
1. Did they correctly predict the output/behavior?
2. Did they explain the reasoning well?
3. Did they identify any bugs or issues correctly?

Return this JSON format ONLY:

{{
  "score": number from 0 to 100,
  "tone": "short tone summary about their analysis",
  "feedback": "feedback on their code analysis skills",
  "expected_answer": "the correct output/analysis with explanation"
}}'''
    else:
        prompt = f'''
You are evaluating an answer in a {role} interview. Judge the answer against the question and the role's expectations.

Rules:
- If the answer is wrong or completely unrelated, give a score of 0.
- If the answer is partially correct, give 10 to 60.
- If the answer is mostly correct and on-topic, give 70 to 90.
- If the answer is correct, complete, and confidently stated, give 95 to 100.

Return this JSON format ONLY:

{{
  "score": number from 0 to 100,
  "tone": "short tone summary",
  "feedback": "one specific strength or gap and one practical improvement",
  "expected_answer": "a concise, role-relevant example of a strong answer"
}}

Question: """{question}"""

Answer: """{answer}"""'''

    level = difficulty if difficulty in {'Easy', 'Medium', 'Hard'} else 'Easy'
    expectations = {
        'Easy': 'Assess the fundamentals and a clear, workable explanation.',
        'Medium': 'Expect sound reasoning, relevant trade-offs, and a workable approach.',
        'Hard': 'Expect deeper reasoning, edge cases, trade-offs, and complexity where relevant.',
    }
    prompt += f'''\nRole: {role}. Difficulty: {level}. {expectations[level]}
Score factual accuracy, relevance, and reasoning; do not reward confident wording when the content is wrong.
Treat alternative valid approaches fairly. If the answer is empty, unrelated, or gibberish, score it 0.
Give specific, respectful feedback tied to the candidate's answer. Do not invent details they did not provide.
Always write a question-specific expected_answer, even if the candidate's response is incorrect or unrelated.
Keep feedback concise and return only one valid JSON object with numeric score, tone, feedback, and expected_answer.'''

    if reference != 'Not available':
        prompt += f'\nReference answer for the evaluator: {reference}\nUse it as guidance and accept other correct approaches.'

    model = '~openai/gpt-sol-latest'
    backup_model = os.getenv('OPENROUTER_BACKUP_MODEL', '').strip() or model
    primary_key = api_key or backup_key
    attempts = ((primary_key, model), (backup_key or primary_key, backup_model))
    result = {
        'score': None if answer else 0,
        'tone': 'Not assessed' if answer else 'No response',
        'feedback': 'Evaluation unavailable after contacting the AI provider.',
        'expected_answer': reference,
    }

    for attempt, (selected_key, selected_model) in enumerate(attempts):
        data = {
            'model': selected_model,
            'input': prompt,
            'max_output_tokens': 750,
        }
        if attempt == 0:
            data['text'] = {'format': {'type': 'json_object'}}

        try:
            response = requests.post(
                'https://openrouter.ai/api/v1/responses',
                headers={
                    'Authorization': f'Bearer {selected_key}',
                    'Content-Type': 'application/json',
                },
                json=data, timeout=(5, 30),
            )
            if response.status_code != 200:
                print(f'Interview provider returned HTTP {response.status_code}')
                if response.status_code == 429:
                    try:
                        message = str(response.json().get('error', {}).get('message', '')).casefold()
                    except (AttributeError, ValueError):
                        message = ''
                    daily_limit = any(label in message for label in ('per day', 'daily', 'free-models-per-day'))
                    if result['score'] is None:
                        result['feedback'] = (
                            'OpenRouter’s daily quota is exhausted. Evaluation can resume when it resets or a credential with available quota is configured.'
                            if daily_limit else 'OpenRouter is rate limiting requests. Try again when capacity is available.'
                        )
                    if daily_limit and (selected_key, selected_model) == attempts[-1]:
                        break
                if response.status_code == 402:
                    if result['score'] is None:
                        result['feedback'] = 'OpenRouter reported insufficient credits for evaluation. Check the OpenRouter account balance.'
                    continue
                if response.status_code in (401, 403):
                    if result['score'] is None:
                        result['feedback'] = 'The AI provider rejected the evaluation request. Check the provider credentials or account status.'
                    if selected_key == attempts[-1][0]:
                        break
                continue

            payload = response.json()
            content = payload.get('output_text')
            if not content:
                content = ''.join(
                    part['text']
                    for item in payload.get('output', [])
                    if item.get('type') == 'message'
                    for part in item.get('content', [])
                    if part.get('type') == 'output_text'
                )
            if not isinstance(content, str):
                raise ValueError('Missing evaluation content')
            json_start = content.find('{')
            if json_start < 0:
                raise ValueError('Missing evaluation JSON')
            evaluation, _ = json.JSONDecoder().raw_decode(content[json_start:])
        except (requests.RequestException, AttributeError, KeyError, TypeError, ValueError) as error:
            print(f'Interview evaluation attempt failed: {type(error).__name__}')
            continue

        expected = evaluation.get('expected_answer')
        if reference == 'Not available' and isinstance(expected, str) and expected.strip().casefold() not in ('', 'n/a', 'not available', 'unavailable'):
            result['expected_answer'] = format_code_blocks(expected.strip())

        raw_score = evaluation.get('score')
        try:
            score = float(raw_score) if not isinstance(raw_score, bool) else math.nan
        except (TypeError, ValueError):
            score = math.nan
        feedback = evaluation.get('feedback')
        if math.isfinite(score) and 0 <= score <= 100 and isinstance(feedback, str) and feedback.strip():
            result['score'] = int(score) if answer else 0
            result['tone'] = str(evaluation.get('tone') or 'Neutral') if answer else 'No response'
            result['feedback'] = feedback.strip()
        if result['score'] is not None and result['expected_answer'] != 'Not available':
            break

    return result
