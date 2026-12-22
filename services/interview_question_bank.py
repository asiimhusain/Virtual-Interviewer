"""Fast, open-ended interview prompts kept separate from the quiz dataset."""

import random


ROLE_TOPICS = {
    "Mobile App Dev": ("offline data synchronization", "mobile app performance", "secure mobile authentication"),
    "Cloud Engineer": ("cloud infrastructure", "service reliability", "deployment automation"),
    "ML Engineer": ("model training", "data pipelines", "model monitoring"),
    "AI Engineer": ("AI model integration", "prompt evaluation", "responsible AI deployment"),
    "Full Stack Dev": ("API design", "frontend and backend integration", "application performance"),
    "Software Engineer": ("data structures", "software architecture", "code quality"),
    "Data Engineer": ("ETL pipelines", "data quality", "data warehouse design"),
    "Business Analyst": ("stakeholder requirements", "process improvement", "business metrics"),
    "Data Analyst": ("data cleaning", "SQL analysis", "experiment results"),
    "UI/UX Designer": ("user research", "accessible interface design", "usability testing"),
    "Product Designer": ("product discovery", "design systems", "user feedback"),
    "QA Engineer": ("test planning", "automation coverage", "defect investigation"),
    "Network Engineer": ("network reliability", "traffic monitoring", "network security"),
    "IoT Engineer": ("device connectivity", "edge processing", "firmware reliability"),
    "Sales Engineer": ("customer requirements", "technical demonstrations", "solution design"),
    "Game Developer": ("gameplay systems", "rendering performance", "player experience"),
    "Blockchain Developer": ("smart contracts", "transaction security", "decentralized architecture"),
}

SOFT_TOPICS = {
    "General Interview": ("an unfamiliar task", "a tight deadline", "constructive feedback"),
    "Behavioral Round": ("a team disagreement", "an unexpected obstacle", "a missed deadline"),
    "HR Round": ("a career setback", "a difficult conversation with a manager", "a change in job responsibilities"),
}

ROLE_TEMPLATES = {
    "Easy": (
        "Can you explain {topic} and why it matters in the {role} role?",
        "How would you start a task involving {topic}?",
        "What problem have you solved using {topic}?",
        "How would you check whether {topic} is working as expected?",
        "What common mistakes should be avoided when working with {topic}?",
        "What tools or methods would you use for {topic}, and why?",
        "How would you explain {topic} to a teammate who is new to it?",
        "What information would you gather before making a decision about {topic}?",
        "When would {topic} be useful in a real project?",
    ),
    "Medium": (
        "What trade-off would you consider when implementing {topic}?",
        "How would you diagnose a failure related to {topic}?",
        "How have you improved a solution involving {topic}?",
        "How would you measure the success of a solution involving {topic}?",
        "What constraints would shape your approach to {topic}?",
        "How would you collaborate with other teams on a project involving {topic}?",
        "How would you test a change involving {topic} before release?",
        "What alternatives would you compare when designing a solution for {topic}?",
        "How would you prioritize competing requirements related to {topic}?",
    ),
    "Hard": (
        "How would you scale a system involving {topic}, and what trade-offs would you make?",
        "How would you investigate an intermittent production failure involving {topic}?",
        "How would you handle conflicting requirements while working on {topic}?",
        "What risks would you expect when migrating a mature system involving {topic}, and how would you reduce them?",
        "How would you evaluate the long-term maintainability of a design involving {topic}?",
        "Suppose a solution involving {topic} performs well in tests but fails in production. What would you examine first?",
        "How would you balance reliability, performance, and cost in a system involving {topic}?",
        "How would you conduct a design review for a complex change involving {topic}?",
        "How would you validate an architectural decision about {topic} with limited data?",
    ),
}

SOFT_TEMPLATES = {
    "Easy": (
        "When have you faced {topic}, and what did you do?",
        "How would you prepare for {topic}?",
        "What did you learn from handling {topic}?",
        "Can you give a specific example of how you handled {topic}?",
        "What would you do first if you encountered {topic}?",
        "How would you know you handled {topic} well?",
        "Who would you involve when dealing with {topic}, and why?",
        "What would you do differently after experiencing {topic}?",
        "How would you explain your approach to {topic} to an interviewer?",
    ),
    "Medium": (
        "When have you faced {topic} and had to adapt your plan?",
        "How would you balance your own priorities with others while handling {topic}?",
        "What would you do if your first approach to {topic} did not work?",
        "What feedback did you receive after dealing with {topic}?",
        "How would you communicate your decisions while handling {topic}?",
        "What trade-offs would you consider when dealing with {topic}?",
        "How would you measure whether your response to {topic} was effective?",
        "What mistake might you make while handling {topic}, and how would you correct it?",
        "How would you support a teammate who was facing {topic}?",
    ),
    "Hard": (
        "When have you faced {topic} with incomplete information, and how did you decide what to do?",
        "How would you handle {topic} if your team disagreed with your approach?",
        "What would you do if handling {topic} put an important commitment at risk?",
        "How would you rebuild trust after a poor outcome involving {topic}?",
        "How would you lead others through {topic} under pressure?",
        "What competing interests would you consider when handling {topic}?",
        "How would you evaluate your decisions about {topic} months later?",
        "How would you handle {topic} while supporting someone affected by it?",
        "What would you change in your team's process after experiencing {topic}?",
    ),
}


def get_interview_questions(role, difficulty, count):
    """Return unique open-ended questions without any quiz options."""
    if role in SOFT_TOPICS:
        topics = SOFT_TOPICS[role]
        templates = SOFT_TEMPLATES[difficulty]
    else:
        topics = ROLE_TOPICS.get(role, ROLE_TOPICS["Software Engineer"])
        templates = ROLE_TEMPLATES[difficulty]

    questions = [template.format(topic=topic, role=role) for topic in topics for template in templates]
    return random.sample(questions, min(count, len(questions)))
