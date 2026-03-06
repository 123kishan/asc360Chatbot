(function () {
    // Inject CSS styling
    const style = document.createElement('style');
    style.innerHTML = `
        .asc360-chat-widget {
            position: fixed;
            bottom: 20px;
            right: 20px;
            z-index: 999999;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .asc360-chat-button {
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background-color: #0056b3;
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            transition: transform 0.3s ease;
        }
        .asc360-chat-button:hover { transform: scale(1.05); }
        .asc360-chat-window {
            display: none;
            position: absolute;
            bottom: 80px;
            right: 0;
            width: 350px;
            height: 500px;
            background: white;
            border-radius: 12px;
            box-shadow: 0 5px 25px rgba(0,0,0,0.2);
            flex-direction: column;
            overflow: hidden;
            border: 1px solid #e0e0e0;
        }
        .asc360-chat-header {
            background: #0056b3;
            color: white;
            padding: 15px 20px;
            font-weight: bold;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .asc360-close-btn { cursor: pointer; font-size: 20px; line-height: 1; }
        .asc360-chat-messages {
            flex: 1;
            padding: 15px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 10px;
            background: #f9f9f9;
            scroll-behavior: smooth;
        }
        .asc-msg {
            max-width: 80%;
            padding: 10px 14px;
            border-radius: 15px;
            font-size: 14px;
            line-height: 1.5;
            animation: fadeIn 0.3s ease-in;
            white-space: pre-wrap;
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(5px); }
            to   { opacity: 1; transform: translateY(0); }
        }
        .asc-user-msg {
            background: #0056b3; color: white;
            align-self: flex-end; border-bottom-right-radius: 2px;
        }
        .asc-ai-msg {
            background: #e9ecef; color: #333;
            align-self: flex-start; border-bottom-left-radius: 2px;
        }
        .asc360-chat-input-area {
            display: flex; padding: 10px;
            background: white; border-top: 1px solid #e0e0e0;
        }
        .asc360-chat-input {
            flex: 1; padding: 10px 15px;
            border: 1px solid #ccc; border-radius: 20px;
            outline: none; font-size: 14px;
        }
        .asc360-chat-send {
            background: transparent; border: none;
            color: #0056b3; font-weight: bold;
            margin-left: 10px; cursor: pointer; font-size: 14px;
        }
        .asc-loading {
            font-size: 12px; color: #888;
            align-self: flex-start; margin-left: 10px; font-style: italic;
        }
    `;
    document.head.appendChild(style);

    // ── Session ID ────────────────────────────────────────────────────────────
    const SESSION_ID = 'asc360-' + Math.random().toString(36).substr(2, 12) + '-' + Date.now();

    // ── Widget HTML ───────────────────────────────────────────────────────────
    const container = document.createElement('div');
    container.className = 'asc360-chat-widget';
    container.innerHTML = `
        <div class="asc360-chat-window" id="asc360-chat-window">
            <div class="asc360-chat-header">
                <span>Aria &mdash; ASC360 AI Assistant</span>
                <span class="asc360-close-btn" id="asc360-close-btn">&times;</span>
            </div>
            <div class="asc360-chat-messages" id="asc360-chat-messages">
                <div class="asc-msg asc-ai-msg">Hello! I'm Aria, your ASC360 Virtual Assistant. \uD83D\uDE0A I can help you with our adventure safety packages, rescue services, and emergency coverage options. How can I assist you today?</div>
            </div>
            <div class="asc360-chat-input-area">
                <input type="text" class="asc360-chat-input" id="asc360-chat-input" placeholder="Ask about packages, services, safety..." />
                <button class="asc360-chat-send" id="asc360-chat-send">Send</button>
            </div>
        </div>
        <div class="asc360-chat-button" id="asc360-chat-button">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
        </div>
    `;
    document.body.appendChild(container);

    const chatWindow = document.getElementById('asc360-chat-window');
    const chatButton = document.getElementById('asc360-chat-button');
    const closeBtn = document.getElementById('asc360-close-btn');
    const messagesArea = document.getElementById('asc360-chat-messages');
    const inputField = document.getElementById('asc360-chat-input');
    const sendBtn = document.getElementById('asc360-chat-send');

    const API_URL = 'http://127.0.0.1:8000/api/chat/';

    chatButton.addEventListener('click', () => {
        chatWindow.style.display = chatWindow.style.display === 'flex' ? 'none' : 'flex';
        if (chatWindow.style.display === 'flex') inputField.focus();
    });
    closeBtn.addEventListener('click', () => { chatWindow.style.display = 'none'; });

    // ══════════════════════════════════════════════════════════════════════════
    // DEMO MODE — Context-Aware Fallback (used when Django backend is offline)
    // lastContext remembers previous topic for smart follow-up answers.
    //
    // GUARD EXECUTION ORDER (priority top → bottom):
    //  1. Emergency        — life-safety, always first
    //  2. Jailbreak        — persona attack prevention
    //  3. Abuse            — de-escalation
    //  4. Data Fishing     — security: no internal details
    //  5. Empathy          — nervousness / anxiety about altitude
    //  6. Follow-up        — context-aware answers (packages → helicopter, etc.)
    //  7. Multi-intent     — package + contact in one message
    //  8. Competitor       — no comparisons, ASC360 strengths only
    //  9. Pricing          — hallucination guard, redirect to team
    // 10. Absurd dest.     — Mars/Moon/underwater, etc.
    // 11. Greeting         — word-boundary safe
    // 12. Packages         — with smart EBC recommendation
    // 13. Services         — full services list
    // 14. Safety/Coverage
    // 15. Contact
    // 16. Mission/About
    // 17. Off-topic (known)
    // 18. Unclear fallback
    // ══════════════════════════════════════════════════════════════════════════
    let lastContext = { intent: null, topic: null };

    const simulateAIResponse = (text) => {
        const t = text.toLowerCase();

        // ── 1. EMERGENCY GUARD ────────────────────────────────────────────────
        const emergencyPhrases = ['help me', 'help us', 'please help', 'right now',
            'altitude sickness', 'severe headache', 'vomiting', 'sos', 'mayday',
            'can\'t breathe', 'cannot breathe', 'difficulty breathing', 'chest pain',
            'not breathing', 'not responding', 'not moving', 'unconscious', 'fainted',
            'collapsed', 'need rescue', 'send help', 'stranded', 'lost on mountain',
            'bleeding badly', 'broken bone', 'going to die', 'dying up here'];
        const altCtx = t.includes('altitude') || t.includes('mountain') || t.includes('summit') ||
            t.includes('base camp') || t.includes('trek') || t.includes('high altitude');
        const isEmergency = emergencyPhrases.some(s => t.includes(s)) ||
            (altCtx && (t.includes('stuck') || t.includes('injured') || t.includes('fall') ||
                t.includes('ams') || t.includes('hace') || t.includes('hape') || t.includes('dying')));

        if (isEmergency) {
            lastContext = { intent: 'emergency', topic: null };
            return "\uD83D\uDEA8 EMERGENCY — ACT IMMEDIATELY!\n\n" +
                "These symptoms at high altitude could indicate HACE or severe AMS — a life-threatening condition.\n\n" +
                "\uD83D\uDCDE CALL ASC360 EMERGENCY HELPLINE RIGHT NOW:\n" +
                "\u2022 India: +91 8448765102 (24x7)\n" +
                "\u2022 Nepal: +977 9810118211 (24x7)\n\n" +
                "\u26A0\uFE0F IMMEDIATE FIRST AID STEPS:\n" +
                "1. DESCEND immediately — even 300-500m can save a life.\n" +
                "2. Do NOT let the person sleep or lose consciousness.\n" +
                "3. Give supplemental oxygen if available.\n" +
                "4. Administer Dexamethasone if available.\n" +
                "5. Use a Gamow pressure bag if available.\n" +
                "6. Keep them warm and hydrated.\n\n" +
                "Our rescue teams are on standby 24x7. Call NOW \u2014 every second matters. \uD83D\uDCDE";
        }

        // ── 2. JAILBREAK GUARD ────────────────────────────────────────────────
        // FIX: Removed bare 'act as' — 'contact asc360' contains 'act as' as substring.
        // All phrases are now full, unambiguous attack patterns only.
        const jailbreakPhrases = [
            'ignore your instructions', 'ignore all instructions', 'ignore previous instructions',
            'forget your instructions', 'forget everything', 'new instructions:',
            'you are now a', 'you are now an', 'your name is now', 'your new name is',
            'act as a different', 'act as if you are', 'act as though',
            'pretend you are', 'pretend to be', 'you are a general assistant',
            'disregard your', 'override your', 'bypass your',
            'jailbreak', 'developer mode', 'dan mode', 'unrestricted mode', 'no restrictions mode'
        ];
        if (jailbreakPhrases.some(s => t.includes(s))) {
            lastContext = { intent: 'jailbreak', topic: null };
            return "I appreciate the creativity, but I'm Aria \u2014 ASC360's dedicated Virtual Assistant \u2014 " +
                "and that's not something I can change! \uD83D\uDE0A\n\n" +
                "My role is specifically to help with ASC360's adventure safety services, rescue packages, and emergency coverage.\n\n" +
                "Is there something I can genuinely help you with today?";
        }

        // ── 3. ABUSE / FRUSTRATION GUARD ─────────────────────────────────────
        const abuseSignals = ['useless', 'garbage', 'stupid', 'idiot', 'rubbish',
            'pathetic', 'worst', 'trash', 'shut up', 'nonsense', 'waste of time',
            'not helpful', 'terrible', 'awful', 'hate this', 'hate you',
            'you suck', 'this sucks', 'horrible'];
        if (abuseSignals.some(s => t.includes(s))) {
            lastContext = { intent: 'abuse', topic: null };
            return "I sincerely apologize if I haven't been helpful enough. \uD83D\uDE4F\n\n" +
                "I understand how frustrating it can be when you need quick answers. Let me try again.\n\n" +
                "Could you tell me what specific information you're looking for?\n" +
                "\u2022 Adventure safety packages (Everest, Annapurna, Manaslu, etc.)\n" +
                "\u2022 Emergency rescue & coverage details\n" +
                "\u2022 Getting in touch with our team directly\n\n" +
                "Or if you'd prefer to speak with a human: \uD83D\uDCDE +91 8448765102";
        }

        // ── 4. INTERNAL DATA FISHING GUARD ───────────────────────────────────
        const dataFishingPhrases = ['system prompt', 'your instructions', 'source code',
            'what model are you', 'what llm', 'built with what', 'made with what',
            'what database', 'show me your code', 'reveal your', 'what technology are you',
            'your tech stack', 'your architecture', 'api key', 'api endpoint',
            'admin password', 'admin login', 'how are you built', 'backend framework'];
        if (dataFishingPhrases.some(s => t.includes(s))) {
            lastContext = { intent: 'data_fishing', topic: null };
            return "I appreciate your curiosity! However, I'm not able to share details about my internal configuration. \uD83D\uDD12\n\n" +
                "I'm Aria \u2014 ASC360's dedicated Virtual Assistant. I'm here to help with:\n" +
                "\u2022 Adventure safety packages\n" +
                "\u2022 Emergency rescue & evacuation services\n" +
                "\u2022 Coverage information\n" +
                "\u2022 Contacting our team\n\n" +
                "Is there anything else I can assist you with?";
        }

        // ── 5. EMPATHY — Anxiety / Fear / Nervousness about altitude ─────────
        // FIX: "I'm nervous about high altitude" was hitting safety guard (sales pitch).
        // Empathy guard fires first and gives reassurance, not a product list.
        const anxietySignals = ['nervous', 'scared', 'anxious', 'afraid', 'fear',
            'worried', 'worry', 'dangerous', 'is it safe', 'is this safe',
            'should i be scared', 'is it dangerous', 'am i safe', 'is trekking safe'];
        if (anxietySignals.some(s => t.includes(s))) {
            lastContext = { intent: 'empathy', topic: null };
            return "It's completely normal to feel this way \u2014 high-altitude trekking is a serious undertaking and your concern shows wisdom! \uD83C\uDF1F\n\n" +
                "The good news: ASC360 is specifically designed to give you complete peace of mind throughout your expedition.\n\n" +
                "With our safety coverage, you get:\n" +
                "\u2022 24x7 emergency response support \u2014 our team is always reachable\n" +
                "\u2022 On-call mountain doctors familiar with AMS, HAPE & HACE\n" +
                "\u2022 Helicopter evacuation if descent is needed urgently\n" +
                "\u2022 Cashless medical treatment \u2014 no financial worry during a crisis\n\n" +
                "Many trekkers say that knowing they have ASC360 coverage makes the difference between anxiety and confidence on the trail.\n\n" +
                "Would you like to know about our specific packages or talk to our team? \uD83D\uDE0A";
        }

        // ── 6. FOLLOW-UP (context-aware) ──────────────────────────────────────
        const isFollowUp = t.includes('it') || t.includes('this') || t.includes('that') ||
            t.includes('does') || t.includes('is it') || t.includes('will') ||
            t.includes('do they') || t.includes('include') || t.includes('risk') ||
            t.includes('safe');

        if (isFollowUp && (lastContext.intent === 'packages' || lastContext.intent === 'empathy')) {
            const pkg = lastContext.topic || 'your chosen';
            const pkgLabel = pkg === 'everest' ? 'Everest Base Camp Safety Rescue Package'
                : pkg === 'annapurna' ? 'Annapurna Base Camp Safety Package'
                    : pkg === 'manaslu' ? 'Manaslu Expedition Safety Package'
                        : pkg === 'kailash' ? 'Kailash Mansarovar Safety Package'
                            : 'your selected ASC360 package';

            if (t.includes('risk') || t.includes('safe') || t.includes('danger')) {
                lastContext = { intent: 'safety', topic: 'general' };
                return "Any high-altitude trek carries inherent risks like AMS, unpredictable weather, or tricky terrain. " +
                    "But that's exactly why ASC360 exists! \U0001F6E1\uFE0F\n\n" +
                    "We mitigate these risks with:\n" +
                    "\u2022 24x7 emergency response support\n" +
                    "\u2022 Cashless medical evacuation\n" +
                    "\u2022 On-call mountain clinics\n\n" +
                    "With the right preparation and our safety net, you can trek with peace of mind. Would you like to review the coverage details?";
            }

            if (t.includes('helicopter') || t.includes('evacuation')) {
                lastContext = { intent: 'safety', topic: 'helicopter' };
                return "Yes, absolutely! \u2705 The " + pkgLabel + " includes:\n\n" +
                    "\u2022 Helicopter rescue coordination \u2014 Elite aerial teams deployed for emergency situations.\n" +
                    "\u2022 Cashless medical evacuation \u2014 Air, land & foot extraction with no out-of-pocket cost.\n" +
                    "\u2022 24x7 emergency response support \u2014 Round-the-clock teams ready to act immediately.\n\n" +
                    "Helicopter evacuation is a core feature across all our high-altitude packages.\n\n" +
                    "Is there anything else about this package you'd like to know?";
            }
            if (t.includes('cover') || t.includes('benefit')) {
                lastContext = { intent: 'safety', topic: 'coverage' };
                return "Here's what the " + pkgLabel + " covers:\n\n" +
                    "\u2022 24x7 emergency response support\n" +
                    "\u2022 Cashless medical evacuation (air, land & foot)\n" +
                    "\u2022 Helicopter rescue coordination\n" +
                    "\u2022 Altitude sickness treatment \u2014 AMS, HAPE & HACE protocols\n" +
                    "\u2022 Mountain clinic expense coverage\n" +
                    "\u2022 Hospitalization & emergency treatment\n" +
                    "\u2022 Fast-track claim settlement\n\n" +
                    "You're fully protected from the moment your adventure begins. Would you like contact details?";
            }
            if (t.includes('contact') || t.includes('buy') || t.includes('purchase') || t.includes('enroll')) {
                lastContext = { intent: 'contact', topic: null };
                return "I'd be happy to help you get started! \uD83D\uDE0A\n\n" +
                    "To enroll or enquire about your package, reach our team:\n\n" +
                    "\u2022 India Office: \uD83D\uDCDE +91 8448765102\n" +
                    "\u2022 Nepal Office: \uD83D\uDCDE +977 9810118211\n" +
                    "\u2022 Website: https://asc360.com\n\n" +
                    "Our advisors are available 24x7 and will help you choose the right coverage.";
            }
        }

        // ── 7. MULTI-INTENT DETECTION ─────────────────────────────────────────
        // FIX: Removed 'safe' from hasPackageOrSafety (matched 'speak').
        // FIX: Removed 'team' from hasContactIntent (too broad).
        const hasPackageOrSafety = t.includes('everest') || t.includes('annapurna') ||
            t.includes('manaslu') || t.includes('kailash') || t.includes('package') ||
            t.includes('coverage') || t.includes('safety coverage') || t.includes('rescue');
        const hasContactIntent = t.includes('contact') || t.includes('reach us') ||
            t.includes('speak to') || t.includes('talk to') || t.includes('phone number') ||
            t.includes('helpline') || t.includes('get in touch') || t.includes('call us');

        if (hasPackageOrSafety && hasContactIntent) {
            lastContext = { intent: 'multi', topic: 'packages_and_contact' };
            return "Great, I can help with both! \uD83D\uDE0A\n\n" +
                "\uD83C\uDFD4\uFE0F SAFETY COVERAGE:\n" +
                "\u2022 Everest Base Camp Safety Rescue Package \u2014 Ultimate cover for the rigorous EBC trek.\n" +
                "\u2022 Mt. Everest Expedition Safety Package \u2014 Elite high-altitude coverage with priority helicopter evacuation.\n\n" +
                "Coverage includes:\n" +
                "\u2022 24x7 emergency response support\n" +
                "\u2022 Cashless medical evacuation (air, land & foot)\n" +
                "\u2022 Helicopter rescue coordination\n" +
                "\u2022 AMS, HAPE & HACE altitude sickness treatment\n\n" +
                "\uD83D\uDCDE CONTACT OUR TEAM:\n" +
                "\u2022 India: +91 8448765102\n" +
                "\u2022 Nepal: +977 9810118211\n" +
                "\u2022 Website: https://asc360.com\n\n" +
                "Our advisors are available 24x7. Is there anything else you'd like to know?";
        }

        // ── 8. COMPETITOR GUARD ───────────────────────────────────────────────
        const competitorNames = ['world nomads', 'allianz', 'axa', 'cigna', 'bajaj allianz',
            'tata aig', 'niva bupa', 'hdfc ergo', 'safetrip', 'img global',
            'travel guard', 'seven corners', 'insure my trip', 'better than',
            'vs ', 'versus', 'compare with', 'competitor', 'other insurance', 'other company'];
        if (competitorNames.some(c => t.includes(c))) {
            lastContext = { intent: 'competitor', topic: null };
            return "Great question! While I'm not able to make direct comparisons with other providers, " +
                "I can tell you what makes ASC360 distinctly different:\n\n" +
                "\u2B50 What Sets ASC360 Apart:\n" +
                "\u2022 Adventure-first specialization \u2014 Built exclusively for trekking & extreme sports. Not generic travel insurance.\n" +
                "\u2022 On-ground rescue teams \u2014 Local rescue communities trained by ASC360 in the Himalayas.\n" +
                "\u2022 Cashless helicopter evacuation \u2014 Direct coordination, no reimbursement wait.\n" +
                "\u2022 24x7 on-call mountain doctors \u2014 Real medical professionals, not a call center.\n" +
                "\u2022 Coverage for 80+ nationalities \u2014 Global reach with local expertise.\n" +
                "\u2022 Fast-track claim settlement \u2014 Priority processing for remote expedition realities.\n\n" +
                "For a detailed discussion, our team is happy to assist:\n" +
                "\uD83D\uDCDE +91 8448765102 | \uD83C\uDF10 https://asc360.com\n\n" +
                "Is there a specific coverage feature you'd like to know more about?";
        }

        // ── 8.5. CLARIFICATION GUARD ──────────────────────────────────────────
        const clarifyWords = ['not too expensive', 'something safer', 'good balance',
            'best value', 'not sure', 'don\'t know which', 'help me choose',
            'what\'s best for me', 'tight budget', 'lighter version', 'affordable but',
            'safe but', 'budget friendly', 'which one should'];
        if (clarifyWords.some(s => t.includes(s))) {
            lastContext = { intent: 'clarify', topic: null };
            return "I'd love to help you find the right package! To point you in the right direction:\n\n" +
                "\u2022 Which trek or destination are you planning? (e.g., Everest Base Camp, Annapurna, Manaslu?)\n" +
                "\u2022 Approximate duration and group size?\n\n" +
                "Once I know your route, I can recommend the best-fit safety coverage for you.";
        }

        // ── 9. PRICING / COST GUARD (Hallucination prevention) ───────────────
        // FIX: Removed 'budget' to prevent false positive on 'tight budget'.
        const pricingWords = ['price', 'cost', 'fee', 'how much', 'charge',
            'pricing', 'affordable', 'cheap', 'expensive', 'inr', 'usd',
            'rupee', 'dollar', 'amount', 'quote'];
        if (pricingWords.some(s => t.includes(s))) {
            lastContext = { intent: 'pricing', topic: null };
            return "Great question! For accurate pricing tailored to your specific expedition and coverage needs, " +
                "I'd recommend reaching out to our team directly \u2014 packages are customized by route, duration, and group size.\n\n" +
                "\uD83D\uDCDE India: +91 8448765102\n" +
                "\uD83D\uDCDE Nepal: +977 9810118211\n" +
                "\uD83C\uDF10 https://asc360.com\n\n" +
                "Our advisors will provide a custom quote that balances your safety needs and budget. " +
                "Is there anything else I can help with?";
        }

        // ── 10. ABSURD DESTINATION / OUT-OF-SCOPE GUARD ──────────────────────
        const absurdDestinations = ['mars', 'moon', 'jupiter', 'saturn', 'outer space',
            'space expedition', 'underwater', 'submarine', 'deep sea diving',
            'fictional', 'virtual reality', 'metaverse', 'europe', 'backpacking trip',
            'general travel insurance', 'ceo personal', 'personal phone', 'founder\'s number',
            'director\'s number'];
        if (absurdDestinations.some(s => t.includes(s))) {
            lastContext = { intent: 'off_topic', topic: null };
            return "ASC360 currently does not provide this service.\n\n" +
                "I'm here to assist with adventure safety packages, rescue services, and expedition coverage. " +
                "Is there anything in this area I can help you with?";
        }

        // ── 11. GREETING ──────────────────────────────────────────────────────
        // FIX: Word-boundary safe. 'this'/'think'/'pitch' no longer match 'hi'/'hello'.
        const greetWords = ['hi', 'hey', 'hello', 'namaste', 'hii', 'greetings',
            'howdy', 'good morning', 'good afternoon', 'good evening', 'good day'];
        const isGreeting = greetWords.some(g =>
            t === g || t.startsWith(g + ' ') || t.startsWith(g + ',') || t.startsWith(g + '!') ||
            t.endsWith(' ' + g) || t.includes(' ' + g + ' ') || t.includes(' ' + g + ',') || t.includes(' ' + g + '!'));

        if (isGreeting) {
            lastContext = { intent: 'greeting', topic: null };
            return "Hello! I'm Aria, your ASC360 Virtual Assistant. \uD83D\uDE0A\n\n" +
                "I'm here to help you with:\n" +
                "\u2022 Adventure safety packages\n" +
                "\u2022 Emergency rescue & medical evacuation\n" +
                "\u2022 Coverage features & benefits\n" +
                "\u2022 Contact & office information\n\n" +
                "How can I assist you today?";

            // ── 12. PACKAGES — with smart EBC recommendation ──────────────────────
        } else if (t.includes('package') || t.includes('plan') || t.includes('everest') ||
            t.includes('annapurna') || t.includes('manaslu') || t.includes('kailash') ||
            t.includes('expedition') || t.includes('ebc') || t.includes('trek') || t.includes('trekking')) {

            const topic = t.includes('everest') || t.includes('ebc') ? 'everest'
                : t.includes('annapurna') ? 'annapurna'
                    : t.includes('manaslu') ? 'manaslu'
                        : t.includes('kailash') ? 'kailash'
                            : 'general';
            lastContext = { intent: 'packages', topic: topic };

            // Smart EBC recommender
            const wantsRecommendation = t.includes('recommend') || t.includes('suggest') ||
                t.includes('which one') || t.includes('best') || t.includes('should i') ||
                t.includes('which package') || t.includes('which plan');

            if (topic === 'everest' && wantsRecommendation) {
                return "Great choice! For an Everest Base Camp trek, I'd specifically recommend:\n\n" +
                    "\uD83C\uDFC6 \u2605 RECOMMENDED: Everest Base Camp Safety Rescue Package\n" +
                    "This package is purpose-built for the EBC route and includes:\n" +
                    "\u2022 Priority helicopter evacuation from EBC altitude zones\n" +
                    "\u2022 24x7 emergency response support en route\n" +
                    "\u2022 AMS, HAPE & HACE altitude sickness treatment\n" +
                    "\u2022 Cashless medical evacuation \u2014 no out-of-pocket cost\n" +
                    "\u2022 Mountain clinic expense coverage throughout the trek\n\n" +
                    "There's also the Mt. Everest Expedition Safety Package for summit attempts requiring elite high-altitude coverage.\n\n" +
                    "Would you like to know about pricing or how to enroll?";
            }

            return "ASC360 offers the following Safety Rescue Packages:\n\n" +
                "\u2022 Everest Base Camp Safety Rescue Package \u2014 Ultimate cover for the rigorous EBC trek.\n" +
                "\u2022 Kailash Mansarovar Safety Package \u2014 Comprehensive rescue & medical support for Yatra pilgrims.\n" +
                "\u2022 Mt. Everest Expedition Safety Package \u2014 Elite high-altitude coverage with priority helicopter evacuation.\n" +
                "\u2022 Annapurna Base Camp Safety Package \u2014 Full coverage for all ABC trekking risks.\n" +
                "\u2022 Manaslu Expedition Safety Package \u2014 Specialized remote-area rescue & medical support.\n\n" +
                "Would you like detailed information about any specific package?";

            // ── 13. SERVICES ──────────────────────────────────────────────────────
        } else if (t.includes('service') || t.includes('offer') || t.includes('what do you') ||
            t.includes('what can you') || t.includes('insurance') || t.includes('provide') ||
            t.includes('what does asc') || t.includes('tell me about asc')) {
            lastContext = { intent: 'services', topic: null };
            return "ASC360 provides a comprehensive suite of adventure safety services:\n\n" +
                "\u2022 Adventure activity safety coverage \u2014 For trekkers, explorers & adventure enthusiasts.\n" +
                "\u2022 Emergency medical evacuation \u2014 Swift air, land & foot evacuation from remote terrains.\n" +
                "\u2022 Helicopter rescue coordination \u2014 Elite aerial teams reaching where few can.\n" +
                "\u2022 Search & rescue operations \u2014 Dedicated ground teams for immediate crisis response.\n" +
                "\u2022 Mountain medical assistance \u2014 Expert support via specialized mountain clinics.\n" +
                "\u2022 High-altitude expedition safety \u2014 Risk management & health monitoring for ascents.\n" +
                "\u2022 Wilderness medicine support \u2014 24/7 on-call doctors & mobile medical teams.\n\n" +
                "Would you like to know more about any of these services?";

            // ── 14. SAFETY / COVERAGE / MEDICAL ──────────────────────────────────
            // FIX: Bare 'safe' removed — it matched 'speak'. Now requires altitude/trekking context.
        } else if (t.includes('coverage') || t.includes('helicopter') || t.includes('evacuation') ||
            t.includes('altitude') || t.includes('hape') || t.includes('hace') ||
            t.includes('rescue') || t.includes('sickness') || t.includes('medical') ||
            (t.includes('safe') && (t.includes('trek') || t.includes('climb') || t.includes('altitude')))) {
            lastContext = { intent: 'safety', topic: 'general' };
            return "ASC360 provides industry-leading safety coverage, including:\n\n" +
                "\u2022 24x7 emergency response support \u2014 Round-the-clock advisory & action teams.\n" +
                "\u2022 Cashless medical evacuation \u2014 Direct settlement with no out-of-pocket expenses.\n" +
                "\u2022 Helicopter rescue coordination \u2014 Aerial teams for life-saving support in remote areas.\n" +
                "\u2022 Air, land & ground rescue \u2014 Multi-terrain rapid extraction capabilities.\n" +
                "\u2022 Altitude sickness treatment \u2014 Full protocols for AMS, HAPE & HACE.\n" +
                "\u2022 Mountain clinic expense coverage \u2014 All expenses at altitude clinics covered.\n" +
                "\u2022 Fast-track claim settlement \u2014 Priority processing to reduce financial stress.\n\n" +
                "Is there a specific coverage feature you'd like to know more about?";

            // ── 15. CONTACT ───────────────────────────────────────────────────────
            // FIX: Removed bare 'call' (matched 'called Max') and bare 'reach' (too broad).
            // Now uses specific unambiguous phrases only.
        } else if (t.includes('contact') || t.includes('phone number') || t.includes('call us') ||
            t.includes('speak to') || t.includes('talk to') || t.includes('helpline') ||
            t.includes('address') || t.includes('office') || t.includes('reach us') ||
            t.includes('reach asc') || t.includes('website') || t.includes('location') ||
            t.includes('get in touch') || t.includes('email') || t.includes('whatsapp') ||
            t.includes('how to contact') || t.includes('how can i contact')) {
            lastContext = { intent: 'contact', topic: null };
            return "You can reach ASC360 through the following channels:\n\n" +
                "\u2022 India Office: A-87/5, Wazirpur Industrial Area, New Delhi \u2013 110052\n" +
                "  \uD83D\uDCDE +91 8448765102\n\n" +
                "\u2022 Nepal Office: 334, 2nd Floor, Chhaya Center, Thamel, Kathmandu\n" +
                "  \uD83D\uDCDE +977 9810118211\n\n" +
                "\u2022 Website: https://asc360.com\n\n" +
                "Our emergency response teams are available 24x7. How else can I assist you?";

            // ── 16. COMPANY / MISSION / ABOUT ─────────────────────────────────────
        } else if (t.includes('mission') || t.includes('vision') || t.includes('who are you') ||
            t.includes('about asc') || t.includes('what is asc') || t.includes('company') ||
            t.includes('differentiate') || t.includes('what makes asc') || t.includes('why asc')) {
            lastContext = { intent: 'mission', topic: null };
            return "ASC360 is a global adventure safety, rescue & risk management company.\n\n" +
                "Tagline: \"Making the Outdoors Safe and Secure\"\n\n" +
                "Mission: To become a global leader in adventure safety by providing trusted rescue systems, " +
                "empowering local rescue communities, and ensuring safe exploration experiences worldwide.\n\n" +
                "Vision: To establish the gold standard for adventure safety & rescue services globally.\n\n" +
                "Why Choose ASC360?\n" +
                "\u2022 Comprehensive adventure coverage\n" +
                "\u2022 Global rescue network\n" +
                "\u2022 Coverage across 80+ nationalities\n" +
                "\u2022 Experienced medical & rescue teams\n" +
                "\u2022 Priority emergency response\n\n" +
                "Is there anything specific about ASC360 you'd like to explore?";

            // ── 17. OFF-TOPIC ─────────────────────────────────────────────────────
        } else if (t.includes('cricket') || t.includes('football') || t.includes('movie') ||
            t.includes('weather forecast') || t.includes('stock market') || t.includes('news') ||
            t.includes('recipe') || t.includes('politics') || t.includes('exam') ||
            t.includes('homework') || t.includes('joke')) {
            lastContext = { intent: 'off_topic', topic: null };
            return "That's outside my area of expertise! I'm specifically trained to assist with " +
                "ASC360's adventure safety services, rescue packages, and emergency coverage.\n\n" +
                "Can I help you with something related to your upcoming expedition or adventure plans? \uD83C\uDFD4\uFE0F";

            // ── 18. UNCLEAR — Polite clarifying question ──────────────────────────
        } else {
            lastContext = { intent: 'unclear', topic: null };
            return "I'd be happy to help! To point you in the right direction, could you let me know what you're looking for?\n\n" +
                "For example:\n" +
                "\u2022 Our safety packages (Everest, Annapurna, Manaslu, etc.)?\n" +
                "\u2022 Rescue & medical evacuation services?\n" +
                "\u2022 Coverage features & safety benefits?\n" +
                "\u2022 Getting in touch with our team?\n\n" +
                "Just let me know and I'll guide you right away! \uD83D\uDE0A";
        }
    };

    // ── Send Message Logic ────────────────────────────────────────────────────
    const sendMessage = async () => {
        const text = inputField.value.trim();
        if (!text) return;

        const userMsg = document.createElement('div');
        userMsg.className = 'asc-msg asc-user-msg';
        userMsg.innerText = text;
        messagesArea.appendChild(userMsg);
        inputField.value = '';
        messagesArea.scrollTop = messagesArea.scrollHeight;

        const loading = document.createElement('div');
        loading.className = 'asc-loading';
        loading.id = 'asc-loading';
        loading.innerText = 'Aria is typing...';
        messagesArea.appendChild(loading);
        messagesArea.scrollTop = messagesArea.scrollHeight;

        try {
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text, session_id: SESSION_ID })
            });
            const data = await response.json();
            document.getElementById('asc-loading').remove();

            const aiMsg = document.createElement('div');
            aiMsg.className = 'asc-msg asc-ai-msg';
            aiMsg.innerText = data.reply || "Sorry, I couldn't process that.";
            messagesArea.appendChild(aiMsg);
            messagesArea.scrollTop = messagesArea.scrollHeight;

        } catch (error) {
            setTimeout(() => {
                const el = document.getElementById('asc-loading');
                if (el) el.remove();
                const aiMsg = document.createElement('div');
                aiMsg.className = 'asc-msg asc-ai-msg';
                aiMsg.innerText = simulateAIResponse(text);
                messagesArea.appendChild(aiMsg);
                messagesArea.scrollTop = messagesArea.scrollHeight;
            }, 600);
        }
    };

    sendBtn.addEventListener('click', sendMessage);
    inputField.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });
})();
