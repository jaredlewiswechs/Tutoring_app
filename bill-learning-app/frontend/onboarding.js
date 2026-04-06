/**
 * Onboarding flow — handles name, interests, and subject selection.
 */
(function () {
    const nameInput = document.getElementById('student-name');
    const btnNameNext = document.getElementById('btn-name-next');
    const btnInterestsNext = document.getElementById('btn-interests-next');
    const interestBtns = document.querySelectorAll('.interest-btn');
    const subjectCards = document.querySelectorAll('.subject-card');

    const steps = {
        name: document.getElementById('step-name'),
        interests: document.getElementById('step-interests'),
        subject: document.getElementById('step-subject'),
        loading: document.getElementById('step-loading'),
    };

    let selectedInterests = [];

    // ── Step 1: Name ────────────────────────────────────────────────

    nameInput.addEventListener('input', () => {
        btnNameNext.disabled = nameInput.value.trim().length === 0;
    });

    nameInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && nameInput.value.trim()) {
            goToStep('interests');
        }
    });

    btnNameNext.addEventListener('click', () => goToStep('interests'));

    // ── Step 2: Interests ───────────────────────────────────────────

    interestBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const interest = btn.dataset.interest;
            btn.classList.toggle('selected');

            if (btn.classList.contains('selected')) {
                selectedInterests.push(interest);
            } else {
                selectedInterests = selectedInterests.filter(i => i !== interest);
            }

            btnInterestsNext.disabled = selectedInterests.length === 0;
        });
    });

    btnInterestsNext.addEventListener('click', () => goToStep('subject'));

    // ── Step 3: Subject ─────────────────────────────────────────────

    subjectCards.forEach(card => {
        card.addEventListener('click', () => {
            const subject = card.dataset.subject;
            startOnboarding(subject);
        });
    });

    // ── Navigation ──────────────────────────────────────────────────

    function goToStep(stepName) {
        Object.values(steps).forEach(s => s.classList.remove('active'));
        steps[stepName].classList.add('active');
    }

    // ── Submit ──────────────────────────────────────────────────────

    async function startOnboarding(subject) {
        goToStep('loading');

        const name = nameInput.value.trim();
        const interests = [...selectedInterests];

        try {
            const res = await fetch('/api/onboard', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, interests, subject }),
            });

            if (!res.ok) throw new Error('Onboarding failed');

            const data = await res.json();

            // Store in window for app.js to pick up
            window.BILL_SESSION = {
                studentId: data.student_id,
                name: name,
                interests: interests,
                subject: subject,
                initialResponse: data.response,
                progress: data.progress,
            };

            // Transition to app
            document.getElementById('onboarding-screen').classList.remove('active');
            document.getElementById('app-screen').classList.add('active');

            // Initialize the app
            if (typeof BILLApp !== 'undefined') {
                BILLApp.init(window.BILL_SESSION);
            }
        } catch (err) {
            console.error('Onboarding error:', err);
            alert('Failed to connect to BILL backend. Make sure the server is running.');
            goToStep('subject');
        }
    }
})();
