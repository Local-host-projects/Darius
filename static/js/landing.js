// Darius public landing page — the story before the workspace.
import { icon, logoMark } from './icons.js';

export function landingView(root, { signedIn = false } = {}) {
  const navAction = signedIn
    ? `<a class="btn btn-small btn-primary" href="/dashboard" data-link>Open workspace ${icon('arrowRight')}</a>`
    : `<a class="btn btn-small btn-ghost land-signin" href="/login" data-link>Sign in</a>
       <a class="btn btn-small btn-primary" href="/login?mode=signup" data-link>Start free ${icon('arrowRight')}</a>`;

  const heroAction = signedIn
    ? `<a class="btn btn-primary btn-lg" href="/dashboard" data-link>Open your workspace ${icon('arrowRight')}</a>`
    : `<a class="btn btn-primary btn-lg" href="/login?mode=signup" data-link>Create your first agent ${icon('arrowRight')}</a>`;

  const payAction = signedIn
    ? `<a class="btn btn-primary" href="/dashboard" data-link>Open your workspace ${icon('arrowRight')}</a>`
    : `<a class="btn btn-primary" href="/login?mode=signup" data-link>Start capturing leads ${icon('arrowRight')}</a>`;

  root.innerHTML = `
  <div class="landing">
    <header class="land-nav">
      <div class="land-nav-inner">
        <a class="brand" href="/" data-link aria-label="Darius home">
          ${logoMark()}
          <span class="brand-copy">
            <span class="brand-name">Darius</span>
            <span class="brand-tag">Outward-facing agent</span>
          </span>
        </a>
        <nav class="land-nav-links" aria-label="Landing">
          <a href="#problem">Why Darius</a>
          <a href="#how">How it works</a>
          <a href="#product">Product</a>
          <a href="#payments">Payments</a>
        </nav>
        <div class="land-nav-actions">${navAction}</div>
      </div>
    </header>

    <main>
      <section class="land-hero">
        <div class="land-hero-copy" data-reveal>
          <p class="eyebrow land-hero-eyebrow"><span class="land-live-dot"></span> Built for businesses that sell in DMs</p>
          <h1 class="land-title">Your next customer is already in the DMs.<br><span class="land-mark">Darius makes sure you don't lose them.</span></h1>
          <p class="land-lede">One shareable link turns a chat into a qualified lead — name, need, budget, timeline and the best way to reach them — in a living sheet you can query, reply from and close.</p>
          <div class="land-cta">
            ${heroAction}
            <a class="btn btn-ghost btn-lg" href="#how">See how it works ${icon('arrowDown')}</a>
          </div>
          <div class="land-trust">
            <span>${icon('lock')} Private 1:1</span>
            <span>${icon('sparkle')} AI disclosed</span>
            <span>${icon('card')} Payment-ready</span>
            <span>${icon('globe')} Built in Lagos</span>
          </div>
        </div>

        <div class="land-hero-art" aria-hidden="true" data-reveal>
          <article class="land-chat">
            <header class="land-chat-head">
              <span class="land-chat-mark">${logoMark()}</span>
              <div class="land-chat-who"><b>Ada Studio</b><span>Portrait intake</span></div>
              <i class="land-online"></i>
            </header>
            <div class="land-chat-body">
              <div class="land-msg agent">Hi! What kind of portraits are you dreaming of?</div>
              <div class="land-msg user">A family session this weekend. Budget around ₦150k.</div>
              <div class="land-msg agent">Lovely. What's the best number for WhatsApp?</div>
              <div class="land-extract">
                <div><span>Need</span><b>Family portrait</b></div>
                <div><span>Budget</span><b>₦150,000</b></div>
                <div><span>Timeline</span><b>This weekend</b></div>
                <div><span>Contact</span><b>WhatsApp</b></div>
              </div>
            </div>
          </article>

          <article class="land-sheet">
            <header class="land-sheet-head">
              <b>Leads</b>
              <span class="land-sheet-live"><i></i> Live</span>
            </header>
            <div class="land-sheet-row head"><span>Name</span><span>Need</span><span>Budget</span><span>Grade</span></div>
            <div class="land-sheet-row"><b>Ada O.</b><span>Family</span><span>₦150k</span><em class="land-grade hot">Hot</em></div>
            <div class="land-sheet-row"><b>Tunde A.</b><span>Brand</span><span>₦320k</span><em class="land-grade warm">Warm</em></div>
            <div class="land-sheet-row"><b>Zainab M.</b><span>Wedding</span><span>₦90k</span><em class="land-grade new">New</em></div>
          </article>

          <div class="land-pay">
            <span class="land-pay-icon">${icon('card')}</span>
            <div><b>Deposit link sent</b><span>₦75,000 · booking secured</span></div>
            <em>${icon('check')}</em>
          </div>

          <div class="land-float-tag">${icon('shield')} Private 1:1</div>
        </div>
      </section>

      <section class="land-strip" aria-label="Where Darius fits">
        <p>Made for the way you already sell</p>
        <div class="land-strip-row">
          <span>WhatsApp enquiries</span><i></i>
          <span>Instagram DMs</span><i></i>
          <span>Repeat customers</span><i></i>
          <span>Event season</span><i></i>
          <span>Word of mouth</span>
        </div>
      </section>

      <section class="land-problem-wrap" id="problem">
        <div class="land-problem" data-reveal>
          <div class="land-problem-copy">
            <p class="eyebrow eyebrow-light">The quiet revenue leak</p>
            <h2 class="land-h2 light">Every week, good leads disappear into unanswered DMs.</h2>
            <p>Not because the business is bad. Because a conversation is not a system — and the details live in three screens of chat, a notebook, and someone's memory.</p>
          </div>
          <div class="land-problem-grid">
            <article><span>01</span><h3>Forms feel like paperwork</h3><p>People abandon a twelve-field form. They will happily answer one good question.</p></article>
            <article><span>02</span><h3>DMs get buried</h3><p>The best enquiry of the week is three screens up, still waiting for a reply.</p></article>
            <article><span>03</span><h3>CRMs are too heavy</h3><p>You don't need sales ops. You need the details in one place, ready to act on.</p></article>
          </div>
        </div>
      </section>

      <section class="land-section" id="how">
        <div class="land-section-head" data-reveal>
          <p class="eyebrow">How it works</p>
          <h2 class="land-h2">One link. One conversation. One very tidy lead.</h2>
          <p>No forms to design. No CRM to learn. The conversation does the work.</p>
        </div>
        <div class="land-steps">
          <article class="land-step" data-reveal>
            <div class="land-step-top"><span class="land-step-num">01</span><span class="land-step-icon">${icon('link')}</span></div>
            <h3>Share one link</h3>
            <p>Put it in your bio, your WhatsApp status, or a reply. One link per agent — no app for the customer to install.</p>
            <div class="land-mini land-mini-link">
              <span>darius.app/c/ada-studio</span>
              <em>${icon('copy')}</em>
            </div>
          </article>
          <article class="land-step" data-reveal>
            <div class="land-step-top"><span class="land-step-num">02</span><span class="land-step-icon">${icon('message')}</span></div>
            <h3>The agent asks</h3>
            <p>One question at a time, adapting to what they say. It captures the details a form would flatten — in the customer's own words.</p>
            <div class="land-mini land-mini-chat">
              <span class="agent">What's your budget looking like?</span>
              <span class="user">Around 150k, flexible for the right person.</span>
            </div>
          </article>
          <article class="land-step" data-reveal>
            <div class="land-step-top"><span class="land-step-num">03</span><span class="land-step-icon">${icon('table')}</span></div>
            <h3>You get the lead</h3>
            <p>A clean row appears with need, budget, timeline and contact. Ask the sheet a question, then reply in the same private thread.</p>
            <div class="land-mini land-mini-table">
              <div><b>Ada O.</b><span>Family</span><em>₦150k</em></div>
              <div><b>Tunde A.</b><span>Brand</span><em>₦320k</em></div>
            </div>
          </article>
        </div>
      </section>

      <section class="land-section land-product" id="product">
        <div class="land-product-copy" data-reveal>
          <p class="eyebrow">The product</p>
          <h2 class="land-h2">Not another chatbot. An outward-facing agent.</h2>
          <p class="land-product-lede">Every answer is extracted into a structured record as the conversation happens. The result is a spreadsheet that reads like your business — and answers questions in plain language.</p>
          <ul class="land-checks">
            <li>${icon('check')}<div><b>Adaptive interviews</b><span>No repeated questions. No interrogation. Just a good conversation.</span></div></li>
            <li>${icon('check')}<div><b>Live structured records</b><span>Need, budget, urgency and contact — extracted while they type.</span></div></li>
            <li>${icon('check')}<div><b>Semantic zoom</b><span>Ask "who is urgent and has a budget?" and get people, not rows.</span></div></li>
            <li>${icon('check')}<div><b>One-to-one replies</b><span>Every lead keeps a private thread. Broadcast only when it helps.</span></div></li>
          </ul>
          <a class="text-link" href="#payments">See how it closes a booking ${icon('arrowRight')}</a>
        </div>
        <div class="land-product-art" data-reveal>
          <div class="land-query">${icon('search')}<span>who is urgent and has a budget?</span><em>Ask</em></div>
          <div class="land-table">
            <div class="land-table-row head"><span>Name</span><span>Need</span><span>Budget</span><span>When</span><span>Grade</span></div>
            <div class="land-table-row"><b>Ada Okafor</b><span>Family portrait</span><span>₦150,000</span><span>This weekend</span><em class="land-grade hot">Hot</em></div>
            <div class="land-table-row"><b>Tunde Adeyemi</b><span>Brand shoot</span><span>₦320,000</span><span>Next week</span><em class="land-grade hot">Hot</em></div>
            <div class="land-table-row"><b>Zainab Musa</b><span>Wedding</span><span>₦90,000</span><span>December</span><em class="land-grade warm">Warm</em></div>
            <div class="land-table-row"><b>Chidi Eze</b><span>Headshots</span><span>₦60,000</span><span>Flexible</span><em class="land-grade new">New</em></div>
          </div>
          <div class="land-table-foot">
            <span>${icon('sparkle')} 4 records extracted from 4 conversations</span>
            <span class="land-table-count">2 hot leads</span>
          </div>
        </div>
      </section>

      <section class="land-section land-features">
        <div class="land-section-head" data-reveal>
          <p class="eyebrow">Everything in one loop</p>
          <h2 class="land-h2">From attention to action, without the busywork.</h2>
        </div>
        <div class="land-feature-grid">
          <article data-reveal><span class="land-feature-icon">${icon('link')}</span><h3>One link, every channel</h3><p>Bio, status, DM reply, QR code. The same agent works wherever your customers already are.</p></article>
          <article data-reveal><span class="land-feature-icon">${icon('message')}</span><h3>Conversations, not forms</h3><p>Warm, one-question-at-a-time interviews that feel like talking to a person who is paying attention.</p></article>
          <article data-reveal><span class="land-feature-icon">${icon('table')}</span><h3>A sheet that fills itself</h3><p>Every reply becomes a clean row. Fix a value by hand when the customer changes their mind.</p></article>
          <article data-reveal><span class="land-feature-icon">${icon('search')}</span><h3>Ask in plain language</h3><p>"Who is urgent?", "Who has a budget over 200k?", "Who mentioned December?" The sheet answers.</p></article>
          <article data-reveal><span class="land-feature-icon">${icon('broadcast')}</span><h3>Reply once, reach the slice</h3><p>Send a personal note to one person, or a thoughtful broadcast to everyone who matches.</p></article>
          <article data-reveal><span class="land-feature-icon">${icon('card')}</span><h3>Payment-ready threads</h3><p>Drop your Flutterwave payment link into the conversation while the interest is still warm.</p></article>
        </div>
      </section>

      <section class="land-payments-wrap" id="payments">
        <div class="land-payments" data-reveal>
          <div class="land-payments-copy">
            <p class="eyebrow">From conversation to cash</p>
            <h2 class="land-h2">The chat ends with a booking, not a maybe.</h2>
            <p>Darius captures budget and urgency while the interest is fresh. Reply in the same private thread and send a Flutterwave payment link — the deposit lands before the lead goes cold.</p>
            <div class="land-pay-flow">
              <span><i>01</i> Qualified lead</span>
              <em>${icon('arrowRight')}</em>
              <span><i>02</i> Private reply</span>
              <em>${icon('arrowRight')}</em>
              <span><i>03</i> Deposit paid</span>
            </div>
            ${payAction}
          </div>
          <div class="land-receipt" aria-hidden="true">
            <div class="land-receipt-top"><span>Deposit request</span><em>Paid</em></div>
            <p class="land-receipt-amount">₦75,000</p>
            <p class="land-receipt-for">Family portrait · Ada Okafor</p>
            <div class="land-receipt-rows">
              <div><span>Reference</span><b>DRS-1042</b></div>
              <div><span>Session</span><b>Sat, 6 Dec</b></div>
              <div><span>Balance</span><b>₦75,000</b></div>
              <div><span>Processed by</span><b>Flutterwave</b></div>
            </div>
            <div class="land-receipt-foot">${icon('check')} Booking confirmed — thread stays open</div>
          </div>
        </div>
      </section>

      <section class="land-section" id="usecases">
        <div class="land-section-head" data-reveal>
          <p class="eyebrow">Who it's for</p>
          <h2 class="land-h2">If you sell in DMs, Darius is your front door.</h2>
          <p>One product, shaped by the questions each business actually needs to ask.</p>
        </div>
        <div class="land-usecase-grid">
          <article data-reveal><span>${icon('user')}</span><h3>Photographers & studios</h3><p>Session type, mood, budget, date, location.</p></article>
          <article data-reveal><span>${icon('clock')}</span><h3>Event vendors</h3><p>Guest count, date, package, deposit readiness.</p></article>
          <article data-reveal><span>${icon('shield')}</span><h3>Clinics & salons</h3><p>Service, availability, preferences, follow-up.</p></article>
          <article data-reveal><span>${icon('globe')}</span><h3>Realtors</h3><p>Area, budget, timeline, must-haves.</p></article>
          <article data-reveal><span>${icon('sliders')}</span><h3>Consultants</h3><p>Problem, scope, decision window, budget.</p></article>
          <article data-reveal><span>${icon('broadcast')}</span><h3>Small teams</h3><p>One shared inbox for every enquiry, without the CRM weight.</p></article>
        </div>
      </section>

      <section class="land-final" data-reveal>
        <p class="eyebrow">Start listening</p>
        <h2 class="land-final-title">Talk once.<br><span class="land-mark">Reach a thousand.</span></h2>
        <p>Create an agent in under a minute. Share one link. Let the conversations come in — and keep every detail.</p>
        <div class="land-cta center">
          ${heroAction}
          ${signedIn ? '' : `<a class="btn btn-ghost btn-lg" href="/login" data-link>Sign in</a>`}
        </div>
        <p class="land-fine">Free to start · No credit card · Works on any phone</p>
      </section>
    </main>

    <footer class="land-foot">
      <div class="land-foot-inner">
        <div class="land-foot-brand">
          <a class="brand" href="/" data-link aria-label="Darius home">
            ${logoMark()}
            <span class="brand-copy"><span class="brand-name">Darius</span><span class="brand-tag">Outward-facing agent</span></span>
          </a>
          <p>Conversations in. Qualified leads out.</p>
        </div>
        <nav class="land-foot-links" aria-label="Footer">
          <a href="#problem">Why Darius</a>
          <a href="#how">How it works</a>
          <a href="#product">Product</a>
          <a href="#payments">Payments</a>
          ${signedIn ? `<a href="/dashboard" data-link>Workspace</a>` : `<a href="/login" data-link>Sign in</a>`}
        </nav>
        <p class="land-foot-note">Built in Lagos for people who sell in DMs. © 2026 Darius.</p>
      </div>
    </footer>
  </div>`;

  const reveals = root.querySelectorAll('[data-reveal]');
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    reveals.forEach((el) => el.classList.add('is-in'));
    return;
  }
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-in');
      observer.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  reveals.forEach((el) => observer.observe(el));
}
