import pytest

from matcher.skills import extract_skills


def names(text: str) -> set[str]:
    return {s.name for s in extract_skills(text)}


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Built services in Python and JavaScript", {"Python", "JavaScript"}),
        ("Experience with C# and .NET Core", {"C#", ".NET"}),
        ("Strong C++ skills", {"C++"}),
        ("Trained models with sklearn and pytorch", {"scikit-learn", "PyTorch"}),
        ("Shipped a Node.js API", {"Node.js"}),
        ("Natural language processing and computer vision", {"NLP", "Computer Vision"}),
        ("Deployed on Microsoft Azure with GitHub Actions", {"Azure", "CI/CD", "Git"}),
        ("Languages: C, C++, Python", {"C", "C++", "Python"}),
        ("Python, R and SQL", {"Python", "R", "SQL"}),
    ],
)
def test_extracts_expected_skills(text, expected):
    assert expected <= names(text)


@pytest.mark.parametrize(
    "text, unexpected",
    [
        ("JavaScript developer", "Java"),
        ("Strong C++ skills", "C"),
        ("I'll go to the office", "Go"),
        ("Rest assured, I am a team player", "REST APIs"),
        ("Plan A or plan B", "R"),
        ("Scheduled CV screening calls", "Computer Vision"),
        ("You will excel in a fast paced team", "Excel"),
        ("Spring 2026 internship", "Spring"),
    ],
)
def test_avoids_false_positives(text, unexpected):
    assert unexpected not in names(text)


def test_matches_across_hyphen_and_space_variants():
    assert "Fine-tuning" in names("fine tuning transformers")
    assert "Fine-tuning" in names("finetuning")
    assert "Machine Learning" in names("machine-learning engineer")
