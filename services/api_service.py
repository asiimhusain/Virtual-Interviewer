# This code is written by - Asim Husain
import os
import requests
import random
import re
import json
import math
from textblob import TextBlob
from services.interview_question_bank import get_interview_questions

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
QUESTIONS_DATASET_PATH = os.path.join(BASE_DIR, 'questions.json')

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

ROLE_CATEGORY = {
    "General Interview": "general",
    "Behavioral Round": "behavioral",
    "HR Round": "hr",
    "Mobile App Dev": "technical",
    "Cloud Engineer": "technical",
    "ML Engineer": "technical",
    "AI Engineer": "technical",
    "Full Stack Dev": "technical",
    "Software Engineer": "technical",
    "Data Engineer": "technical",
    "Business Analyst": "analytics",
    "Data Analyst": "analytics",
    "UI/UX Designer": "design",
    "Product Designer": "design",
    "QA Engineer": "technical",
    "Network Engineer": "technical",
    "IoT Engineer": "technical",
    "Sales Engineer": "technical",
    "Game Developer": "technical",
    "Blockchain Developer": "technical",
}

ROLE_DOMAIN_CONTEXT = {
    "Mobile App Dev": "mobile application architecture, platform-specific optimization, and user-centric performance considerations",
    "Cloud Engineer": "cloud-native architectures, distributed systems, scalability, and DevOps automation",
    "ML Engineer": "machine learning model development, data pipelines, experimentation, and deployment",
    "AI Engineer": "artificial intelligence systems, model lifecycle management, and responsible AI practices",
    "Full Stack Dev": "end-to-end web development, API design, frontend-backend integration, and deployment",
    "Software Engineer": "core software engineering concepts, algorithms, system design, and best practices",
    "Data Engineer": "data pipelines, ETL processes, data warehousing, and large-scale processing",
    "QA Engineer": "software testing strategies, automation frameworks, quality assurance, and reliability",
    "Network Engineer": "network protocols, infrastructure design, security, and performance optimization",
    "IoT Engineer": "IoT architectures, embedded systems, edge computing, and device communication",
    "Sales Engineer": "technical solution design, customer requirements discovery, demos, and integrations",
    "Game Developer": "game engines, graphics programming, gameplay systems, and performance tuning",
    "Blockchain Developer": "distributed ledgers, consensus mechanisms, smart contracts, and decentralized applications",
}

ROLE_ANALYTICS_FOCUS = {
    "Business Analyst": "business process analysis, stakeholder requirements, and turning data into actionable recommendations",
    "Data Analyst": "data interpretation, SQL expertise, experimentation design, and metrics storytelling",
}

ROLE_DESIGN_FOCUS = {
    "UI/UX Designer": "user research, interaction design, prototyping, accessibility, and usability testing",
    "Product Designer": "product discovery, cross-functional collaboration, design systems, and holistic product thinking",
}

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


def _build_technical_prompts(role, focus):
    base_intro = f"You are acting as a professional interviewer for the **{role}** position."
    domain_line = f"Use a realistic task involving {focus}. Ask about a decision or problem faced on the job, not a textbook definition."

    return {
        "code_output": f"""{base_intro}
{domain_line}
Ask exactly ONE **code-based interview question** where the candidate must analyze a complete code snippet and predict its outcome or identify issues relevant to the {role} domain.

✅ The question MUST include a properly formatted ```code block``` using Python, JavaScript, Java, C++, or another appropriate language
✅ The code block must contain ONLY code — no inline comments or explanations
✅ End with a clear question such as:
  - "What will be the output of this code?"
  - "Identify the bug in this function"
  - "What does this program do?"
  - "Explain the behavior of this snippet"

❌ Do NOT include comments in the code
❌ Do NOT ask the candidate to write new code within this question""",

        "write_program": f"""{base_intro}
{domain_line}
Ask exactly ONE **programming problem** where the candidate must write code to solve a challenge that arises in {focus}.

✅ Present a precise problem statement with clear input/output expectations
✅ Clarify that the solution can be provided in any programming language
✅ Include example inputs and outputs when helpful
✅ End with an instruction such as:
  - "Write a function to solve this problem"
  - "Implement a solution in any programming language"
  - "Create a program that accomplishes this task"
  - "Develop a function that handles this scenario"

❌ Do NOT provide the solution code
❌ Do NOT switch into theory-only questions""",

        "theoretical": f"""{base_intro}
{domain_line}
Ask exactly ONE **conceptual interview question** covering architecture, system design, trade-offs, or best practices relevant to the {role} responsibilities.

✅ Probe deeper understanding of why certain decisions are made
✅ Keep the question self-contained and free of code blocks
✅ Make the topic align with real challenges faced by a {role}

Examples of acceptable themes:
- How to design a resilient system for {focus}
- Trade-offs between architectural choices in {focus}
- Key principles behind performance, security, or scalability in this domain""",
    }


def _build_analytics_prompt(role, focus):
    return f"""You are acting as a professional interviewer for the **{role}** position.
Ask exactly ONE analytical interview question that requires the candidate to interpret data, reason about metrics, or outline an approach relevant to {focus}.
Use a realistic business situation with enough information to reason from. Ask what the candidate would investigate or recommend, and why.

✅ Provide enough context (tables, experiments, business scenario, or datasets) for the candidate to respond
✅ Keep the question concise yet realistic
✅ End with a direct question that invites structured reasoning

❌ Do NOT provide solutions, hints, or multiple questions
❌ Do NOT rely on bullet lists or fragments"""


def _build_design_prompt(role, focus):
    return f"""You are acting as a professional interviewer for the **{role}** position.
Ask exactly ONE design interview question that explores {focus}.
Describe a real user problem and ask how the candidate would understand it, choose a design, or test the outcome.

✅ Encourage the candidate to describe their process, trade-offs, or critique skills
✅ Keep the scenario grounded in real-world product or experience challenges
✅ Avoid code snippets entirely
✅ End with a single clear question

❌ Do NOT request multiple deliverables
❌ Do NOT provide sample answers or hints"""


def _build_behavioral_prompt(role):
    return f"""You are acting as a professional interviewer leading a **{role}**.
Ask exactly ONE behavioral interview question that explores real experiences with teamwork, leadership, conflict resolution, ownership, or adaptability.
Invite a concrete past example, the candidate's own actions, and the result. Avoid generic strengths or weaknesses questions.

✅ Frame the question as a scenario (past experience or hypothetical) that requires detailed storytelling
✅ Keep the wording respectful and professional
✅ End with a question mark and ensure it stands alone as a single question

❌ Do NOT include multiple questions in one
❌ Do NOT add commentary, hints, or bullet lists"""


def _build_hr_prompt(role):
    return f"""You are acting as a professional interviewer conducting an **{role}**.
Ask exactly ONE question that evaluates organizational fit, communication style, motivation, or alignment with company values.
Use a realistic workplace situation and invite a specific example instead of a yes/no answer.

✅ Keep the question self-contained and respectful
✅ Focus on understanding the candidate's motivations, expectations, or workplace preferences
✅ End with a question mark

❌ Do NOT combine multiple questions
❌ Do NOT include guidance, hints, or answers"""


def _build_general_prompt(role):
    return f"""You are acting as a professional interviewer hosting a **{role}**.
Ask exactly ONE question appropriate for a general screening interview that evaluates communication, problem-solving, or motivation.
Invite a specific example or a clear decision and its reasoning. Avoid stock questions about strengths and weaknesses.

✅ Keep the scenario universal so it applies to candidates from any background
✅ The question must stand alone and end with a single question mark
✅ Focus on experiences, aspirations, or decision-making without requesting code

❌ Do NOT include multiple questions
❌ Do NOT provide hints, examples, or suggested answers"""

# Fetch Interview Questions
def fetch_interview_question(role="Software Engineer", difficulty="Easy"):
    try:
        normalized_role = role or "Software Engineer"
        if normalized_role not in ALLOWED_ROLES:
            normalized_role = "General Interview"

        category = ROLE_CATEGORY[normalized_role]
        target_role = normalized_role

        normalized_difficulty = (difficulty or "Easy").title()
        if normalized_difficulty not in {"Easy", "Medium", "Hard"}:
            normalized_difficulty = "Easy"

        model = os.getenv("OPENROUTER_MODEL", "openrouter/free")

        question_types = ["code_output", "write_program", "theoretical"]

        if category == "technical":
            prompts = _build_technical_prompts(target_role, ROLE_DOMAIN_CONTEXT.get(target_role, "modern engineering challenges"))
            role_prompt = prompts[random.choice(question_types)]
        elif category == "analytics":
            role_prompt = _build_analytics_prompt(target_role, ROLE_ANALYTICS_FOCUS.get(target_role, "analytics and problem solving"))
        elif category == "design":
            role_prompt = _build_design_prompt(target_role, ROLE_DESIGN_FOCUS.get(target_role, "product design and user experience"))
        elif category == "general":
            role_prompt = _build_general_prompt(target_role)
        elif category == "behavioral":
            role_prompt = _build_behavioral_prompt(target_role)
        elif category == "hr":
            role_prompt = _build_hr_prompt(target_role)
        else:
            prompts = _build_technical_prompts(target_role, ROLE_DOMAIN_CONTEXT.get(target_role, "modern engineering challenges"))
            role_prompt = prompts[random.choice(question_types)]

        difficulty_guidance = {
            'Easy': 'Test one core concept or a small task with clear requirements.',
            'Medium': 'Require applying concepts, explaining trade-offs, or handling a realistic constraint.',
            'Hard': 'Require deeper reasoning about edge cases, scale, failure modes, or complexity.',
        }
        full_prompt = f"""{role_prompt}

Difficulty: {normalized_difficulty}. {difficulty_guidance[normalized_difficulty]}
Ask one self-contained, open-ended interview question in natural language.
For code-analysis questions, include a complete fenced code block. For coding tasks, state the expected input and output without giving the solution.
Do not include answer choices, a sample answer, hints, greetings, headings, or several unrelated subquestions.
Return only the question, ending with a question mark."""
        headers = {
            'Authorization': f'Bearer {os.getenv("OPENROUTER_API_KEY")}',
            'Content-Type': 'application/json',
            'HTTP-Referer': 'http://localhost:5000',
            'X-Title': 'python-interviewer'
        }

        data = {
            'model': model,
            'messages': [
                {'role': 'system', 'content': full_prompt},
                {'role': 'user', 'content': 'Ask me one interview question.'}
            ],
            'temperature': 0.7,
            'max_tokens': 650
        }

        response = requests.post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers=headers,
            json=data,
            timeout=(3, 8)
        )

        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message'].get('content')
            if not isinstance(content, str) or not content.strip():
                print("OpenRouter returned an empty interview question; using local questions.")
                return None
            raw = content.strip()

            # Clean the question
            raw = re.sub(r'^\s*\*{0,2}(?:question|q)\*{0,2}\s*[:.)–—-]\s*', '', raw, flags=re.IGNORECASE)
            raw = re.sub(r'^sure[.,:!?]*\s*', '', raw, flags=re.IGNORECASE)
            raw = re.sub(r'^here(\'|`)s.*?:\s*', '', raw, flags=re.IGNORECASE)
            raw = re.sub(r'^[-*\d.]+\s*', '', raw)
            raw = re.sub(r'^\s*Q[:\-–—]?\s*', '', raw, flags=re.IGNORECASE)
            raw = raw.strip()

            # Apply code formatting to ensure proper indentation
            raw = format_code_blocks(raw)

            # Validation 
            has_question_mark = '?' in raw
            has_code_block = '```' in raw
            has_write_instruction = any(word in raw for word in ['Write', 'Implement', 'Create', 'Code'])
            is_valid_length = len(raw) > 10
            
            is_code_output_question = has_code_block and any(word in raw for word in ['output', 'bug', 'What will'])
            is_write_program_question = has_write_instruction and any(word in raw for word in ['function', 'program', 'solution'])
            is_theoretical_question = is_valid_length and has_question_mark and not has_code_block
            
            is_valid = is_code_output_question or is_write_program_question or is_theoretical_question or (is_valid_length and has_question_mark)

            if not is_valid:
                print(f"Invalid/incomplete question received: {raw}")
                return None

            return raw
        else:
            try:
                error = response.json().get('error', {})
                error_message = error.get('message', response.text) if isinstance(error, dict) else str(error)
            except ValueError:
                error_message = response.text
            print(f"OpenRouter API error: {response.status_code} - {error_message}")
            return None

    except Exception as e:
        print(f"Fetch failed: {e}")
        return None

# Batch fetch
def fetch_unique_interview_questions(count, role, difficulty):
    """Return fast, open-ended questions without reading the quiz dataset."""
    normalized_role = role or "General Interview"
    if normalized_role not in ALLOWED_ROLES:
        normalized_role = "General Interview"

    normalized_difficulty = (difficulty or "Easy").title()
    if normalized_difficulty not in {"Easy", "Medium", "Hard"}:
        normalized_difficulty = "Easy"

    return get_interview_questions(normalized_role, normalized_difficulty, count)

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
    deadline_question = question.strip().casefold() == 'what would you do differently after experiencing a tight deadline?'
    suggested_answer = (
        'Next time, I would confirm the deadline and must-have deliverables up front, '
        'break the work into checkpoints, and tell the team early if a dependency puts '
        'delivery at risk. If time ran short, I would agree with the team on what to '
        'defer and protect time to test the essential work.'
        if deadline_question else 'Not available'
    )
    if not answer:
        return {
            "score": 0,
            "tone": "Missing or Weak",
            "feedback": "No answer was submitted. Try explaining your approach next time.",
            "expected_answer": suggested_answer,
        }

    if deadline_question and re.fullmatch(r'[bcdfghjklmnpqrstvwxz]{2,5}[.!?]?', answer, re.IGNORECASE):
        return {
            "score": 0,
            "tone": "Insufficient response",
            "feedback": "Your response does not explain what you would change after working under a tight deadline. Describe one specific change and how it would help.",
            "expected_answer": suggested_answer,
        }

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        return {
            "score": None,
            "tone": "Not assessed",
            "feedback": "AI analysis is unavailable because the API key is missing.",
            "expected_answer": suggested_answer,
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
Keep feedback concise and return only one valid JSON object with numeric score, tone, feedback, and expected_answer.'''

    try:
        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }

        data = {
            'model': os.getenv("OPENROUTER_MODEL", "openrouter/free"),
            'messages': [{'role': 'user', 'content': prompt}],
            'temperature': 0.2,
            'max_tokens': 800,
        }

        response = requests.post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers=headers,
            json=data,
            timeout=(2, 8)
        )

        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message'].get('content')
            text = content.strip() if isinstance(content, str) else ''
            text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text, flags=re.IGNORECASE).strip()
            
            # Parse JSON response
            try:
                json_start = text.find('{')
                if json_start < 0:
                    raise ValueError('No JSON object in evaluation response')
                evaluation, _ = json.JSONDecoder().raw_decode(text[json_start:])
                raw_score = evaluation['score']
                if isinstance(raw_score, bool):
                    raise ValueError('Invalid evaluation score')
                score = float(raw_score)
                if not math.isfinite(score) or not 0 <= score <= 100:
                    raise ValueError('Invalid evaluation score')
                return {
                    'score': int(score),
                    'tone': str(evaluation.get('tone') or 'Neutral'),
                    'feedback': str(evaluation.get('feedback') or 'Review your answer and try adding a specific example.'),
                    'expected_answer': format_code_blocks(str(evaluation.get('expected_answer') or suggested_answer)),
                }
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                return {
                    "score": None,
                    "tone": "Not assessed",
                    "feedback": "The analysis service returned an incomplete response. Please review your answer and try again later.",
                    "expected_answer": suggested_answer
                }
        else:
            print(f'Interview evaluation failed with provider HTTP status {response.status_code}')
            return {
                "score": None,
                "tone": "Not assessed",
                "feedback": "Evaluation service temporarily unavailable. Please continue with your interview.",
                "expected_answer": suggested_answer
            }

    except Exception as e:
        print(f'Interview evaluation failed: {type(e).__name__}')
        return {
            "score": None,
            "tone": "Not assessed",
            "feedback": "Evaluation service temporarily unavailable. Please continue with your interview.",
            "expected_answer": suggested_answer
        }
