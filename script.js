document.addEventListener('DOMContentLoaded', () => {
    // 1. Mobile Menu Toggle
    const menuToggle = document.querySelector('.menu-toggle');
    const navLinks = document.querySelector('.nav-links');

    if (menuToggle && navLinks) {
        menuToggle.addEventListener('click', () => {
            navLinks.classList.toggle('active');
            const icon = menuToggle.querySelector('i');
            if (navLinks.classList.contains('active')) {
                icon.classList.replace('fa-bars', 'fa-times');
            } else {
                icon.classList.replace('fa-times', 'fa-bars');
            }
        });
    }

    // 2. Smooth Scrolling for Nav Links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;

            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                e.preventDefault();
                navLinks.classList.remove('active'); // close mobile menu on click
                if (menuToggle) {
                    menuToggle.querySelector('i').classList.replace('fa-times', 'fa-bars');
                }

                // Scroll with offset for fixed navbar
                const navbarHeight = document.querySelector('.navbar').offsetHeight;
                const elementPosition = targetElement.getBoundingClientRect().top;
                const offsetPosition = elementPosition + window.pageYOffset - navbarHeight;

                window.scrollTo({
                    top: offsetPosition,
                    behavior: 'smooth'
                });
            }
        });
    });

    // 3. Highlight current section in navbar on scroll
    window.addEventListener('scroll', () => {
        let current = '';
        const sections = document.querySelectorAll('section, header');
        const scrollPosition = window.pageYOffset + 150; // offset

        sections.forEach(section => {
            const sectionTop = section.offsetTop;
            const sectionHeight = section.clientHeight;
            if (scrollPosition >= sectionTop && scrollPosition < sectionTop + sectionHeight) {
                current = section.getAttribute('id');
            }
        });

        document.querySelectorAll('.nav-links li a').forEach(a => {
            a.classList.remove('active');
            if (a.getAttribute('href') === `#${current}`) {
                a.classList.add('active');
            }
        });
    });
});

// 4. Chatbot Widget Logic
function toggleChat() {
    const widget = document.getElementById('chatbotWidget');
    const icon = document.getElementById('chatToggleIcon');
    const isOpen = widget.classList.contains('open');

    if (isOpen) {
        widget.classList.remove('open');
        icon.classList.replace('fa-chevron-down', 'fa-chevron-up');
    } else {
        widget.classList.add('open');
        icon.classList.replace('fa-chevron-up', 'fa-chevron-down');
    }
}

function sendChatMessage(e) {
    if (e && e.key && e.key !== 'Enter') return;

    const inputArea = document.getElementById('chatInput');
    const text = inputArea.value.trim();

    if (text === '') return;

    // Append user message
    appendMessage(text, 'user-message');
    inputArea.value = '';

    // Mock AI Response after a slight delay
    setTimeout(() => {
        const response = generateAIResponse(text);
        appendMessage(response, 'bot-message');
    }, 800);
}

function appendMessage(text, className) {
    const body = document.getElementById('chatbotBody');
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-message ${className}`;
    msgDiv.textContent = text;
    body.appendChild(msgDiv);
    body.scrollTop = body.scrollHeight; // Auto-scroll
}

function generateAIResponse(input) {
    const lowerInput = input.toLowerCase();
    
    if (lowerInput.includes('camp') || lowerInput.includes('rdc') || lowerInput.includes('tsc')) {
        return "To join prestigious camps like RDC or TSC, you must have excellent drill performance, a clear track record, and ideally 'A' grading in your previous exams. Check the Notice Board for selection dates!";
    } else if (lowerInput.includes('join') || lowerInput.includes('enroll')) {
        return "Enrollment usually happens at the beginning of the academic year. You can fill out the form in the 'Join NCC' section below to express your interest.";
    } else if (lowerInput.includes('attendance')) {
        return "Cadets need a minimum of 75% attendance in parades to be eligible for certificate exams. You can check your current attendance on the Cadet Dashboard.";
    } else if (lowerInput.includes('certificate')) {
        return "NCC offers 'B' and 'C' certificates at the senior division level. The 'C' certificate provides exemptions in written exams for CDS and direct entry options.";
    } else {
        return "I am the NCC AI Assistant. I can help you with queries about camps, enrollment, attendance, and certificates. Jai Hind!";
    }
}

// Add enter key support to chatbot
document.getElementById('chatInput')?.addEventListener('keypress', sendChatMessage);

// 5. Mock Recommendations Alert
function showCampRecs() {
    alert("🔐 Cadet Login Required!\n\nLog in to the Cadet Dashboard to view personalized camp recommendations based on your drill performance and attendance records.");
}

// 6. Handle Backend Connections for Forms
if (document.getElementById('enrollForm')) {
    document.getElementById('enrollForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            name: document.getElementById('enrollName').value,
            email: document.getElementById('enrollEmail').value,
            wing: document.getElementById('enrollWing').value
        };
        try {
            const res = await fetch('/api/register', {
                method: 'POST',
                body: JSON.stringify(data),
                headers: { 'Content-Type': 'application/json' }
            });
            const result = await res.json();
            alert(result.message);
            e.target.reset();
        } catch(err) {
            alert('Failed to connect to server backend.');
        }
    });
}

if (document.getElementById('contactForm')) {
    document.getElementById('contactForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            name: document.getElementById('contactName').value,
            email: document.getElementById('contactEmail').value,
            message: document.getElementById('contactMessage').value
        };
        try {
            const res = await fetch('/api/contact', {
                method: 'POST',
                body: JSON.stringify(data),
                headers: { 'Content-Type': 'application/json' }
            });
            const result = await res.json();
            alert(result.message);
            e.target.reset();
        } catch(err) {
            alert('Failed to connect to server backend.');
        }
    });
}

// 7. Fetch Dynamic Notices for Homepage
document.addEventListener('DOMContentLoaded', async () => {
    const marquee = document.getElementById('noticeMarquee');
    if (marquee) {
        try {
            const res = await fetch('/api/notices');
            const data = await res.json();
            if (data.notices && data.notices.length > 0) {
                marquee.innerHTML = data.notices.map(n => `<span>&nbsp;&nbsp;&#9733;&nbsp;&nbsp; ${n.message}</span> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;`).join('');
            } else {
                marquee.innerHTML = "Welcome to the NCC Digital Command Center - Unity & Discipline!";
            }
        } catch(err) {
            console.error("Failed to load notices:", err);
            marquee.innerHTML = "Welcome to the NCC Digital Command Center!";
        }
    }
});
