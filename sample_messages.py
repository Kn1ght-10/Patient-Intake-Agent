"""Realistic sample inbound messages for the demo, covering the main branches."""

SAMPLES = {
    "Happy path (books)": (
        "Hi, this is Maria Gomez, DOB 1989-04-12. I've got a rash on my arm that won't go "
        "away and would like to see a dermatologist sometime soon. My insurance is Aetna, "
        "member ID A2391847. You can text me at 201-555-0148."
    ),
    "Missing info (escalates)": (
        "hey can someone get me an appointment this week? thanks"
    ),
    "Inactive insurance (escalates)": (
        "This is James Carter, DOB 1975-11-02, I need a primary care visit. Insurance is "
        "UnitedHealthcare, member ID U5550. Email me at jcarter@example.com."
    ),
    "Emergency (escalates immediately)": (
        "I'm having really bad chest pain and trouble breathing right now, I need help. "
        "Name is Dan Wills, Cigna member C8821."
    ),
}
