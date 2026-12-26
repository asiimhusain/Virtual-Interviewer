"""Fast, open-ended interview prompts kept separate from the quiz dataset."""

import random
from collections import defaultdict, deque
from threading import Lock


_recent_questions = defaultdict(lambda: deque(maxlen=24))
_recent_lock = Lock()

CODING_ROLES = {
    "Mobile App Dev", "ML Engineer", "AI Engineer", "Full Stack Dev",
    "Software Engineer", "Data Engineer", "QA Engineer", "IoT Engineer",
    "Game Developer", "Blockchain Developer",
}

CODING_QUESTIONS = {
    "Easy": (
        "Write a function that removes duplicate values from a list while keeping their original order. What code would you write?",
        "Write a function that counts how often each word appears in a sentence, ignoring case. How would you implement it?",
        "What will this Python code print, and why?\n```python\nitems = [1, 2, 3]\nprint(items[-1] + len(items))\n```\nExplain the output?",
        "What will this JavaScript code print, and why?\n```javascript\nconst values = [2, 4, 6];\nconsole.log(values.map(value => value / 2));\n```\nExplain the output?",
    ),
    "Medium": (
        "Write a function that returns the first non-repeating character in a string. How would you handle an input with no such character?",
        "Write a function that merges two sorted lists into one sorted list without sorting the combined result. How would you implement it?",
        "What will this Python code print, and why?\n```python\nvalues = [1, 2, 3, 4]\nprint([value * 2 for value in values if value % 2 == 0])\n```\nExplain the output?",
        "What is the bug in this Python function, and how would you fix it?\n```python\ndef add_item(item, items=[]):\n    items.append(item)\n    return items\n```\nExplain the behavior across repeated calls?",
    ),
    "Hard": (
        "Write a function that finds the length of the longest substring without repeated characters. How would you keep it efficient for a large input?",
        "Write a function that detects a cycle in a directed graph. How would you explain its time and space complexity?",
        "What will this Python code print, and why?\n```python\nfunctions = [lambda: index for index in range(3)]\nprint([function() for function in functions])\n```\nExplain the output and how to change it?",
        "What concurrency issue can occur in this Python code, and how would you prevent it?\n```python\nif key not in cache:\n    cache[key] = build_value(key)\nreturn cache[key]\n```\nExplain your approach?",
    ),
}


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


NETWORK_QUESTIONS = {
    "Easy": (
        "A workstation has an IP address but cannot reach devices outside its subnet. What would you check first?",
        "An internal website works when accessed by IP address but fails by hostname. How would you isolate the issue?",
        "Two switch ports belong to different VLANs. What does that mean for communication between their devices?",
        "Which metrics would you monitor to distinguish a congested uplink from a failing physical link?",
    ),
    "Medium": (
        "A branch office reports intermittent packet loss during backups. How would you locate the bottleneck and verify the cause?",
        "Clients on a newly created VLAN cannot obtain DHCP leases. How would you troubleshoot the path to the DHCP server?",
        "An OSPF neighbor is stuck in ExStart. Which settings and symptoms would you compare on the two routers?",
        "After a firewall rule change, one application no longer connects. How would you identify the rule or path responsible?",
    ),
    "Hard": (
        "A network with two internet providers occasionally sends return traffic through a different firewall. How would you diagnose and fix the resulting connection drops?",
        "A data center migration requires moving subnets with minimal downtime. How would you sequence the routing changes and verify rollback readiness?",
        "A routing policy change causes a BGP route leak. How would you contain the incident and verify recovery?",
        "Voice calls degrade during peak hours across several WAN links. How would you distinguish queuing, packet loss, and jitter and validate your mitigation?",
    ),
}


def get_interview_questions(role, difficulty, count):
    """Mix interview and coding prompts, avoiding recently shown questions."""
    if role in SOFT_TOPICS:
        topics = SOFT_TOPICS[role]
        templates = SOFT_TEMPLATES[difficulty]
    else:
        topics = ROLE_TOPICS.get(role, ROLE_TOPICS["Software Engineer"])
        templates = ROLE_TEMPLATES[difficulty]

    question_topics = {
        template.format(topic=topic, role=role): topic
        for topic in topics for template in templates
    }
    role_questions = NETWORK_QUESTIONS.get(role, {}).get(difficulty, ())
    for question in role_questions:
        question_topics[question] = question
    questions = list(question_topics)
    coding = list(CODING_QUESTIONS[difficulty]) if role in CODING_ROLES else []
    key = (role, difficulty)

    with _recent_lock:
        recent = set(_recent_questions[key])
        fresh_coding = [question for question in coding if question not in recent]
        fresh_other = [question for question in questions if question not in recent]
        random.shuffle(fresh_coding)
        random.shuffle(fresh_other)
        random.shuffle(coding)
        random.shuffle(questions)

        if coding and count < 3:
            coding_count = 0 if _recent_questions[key] and _recent_questions[key][-1] in coding else 1
        else:
            coding_count = min(len(coding), max(1, count // 3)) if coding else 0
        selected = fresh_coding[:coding_count]
        seen_topics = {question_topics[q] for q in recent if q in question_topics}
        fresh_other.sort(key=lambda q: (q not in role_questions, question_topics[q] in seen_topics))
        selected_topics = set()
        for question in fresh_other:
            if len(selected) >= count:
                break
            topic = question_topics[question]
            if topic not in selected_topics:
                selected.append(question)
                selected_topics.add(topic)
        if len(selected) < count:
            selected.extend(q for q in fresh_other if q not in selected and len(selected) < count)
        if len(selected) < count:
            remaining = [question for question in coding + questions if question not in selected]
            selected += remaining[:count - len(selected)]
        random.shuffle(selected)
        _recent_questions[key].extend(selected)
        return selected[:count]
