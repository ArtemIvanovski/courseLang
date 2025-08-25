from django import template

register = template.Library()


@register.filter
def count_questions(json_data):
    try:
        questions = json_data
        return sum(1 for q in questions if 'question' in q)
    except (TypeError, ValueError):
        return 0


@register.filter
def answer(json_data):
    try:
        questions = json_data
        answer = []
        for q in questions:
            answer.append(q['correct_answer'])
        return answer
    except (TypeError, ValueError):
        return []
