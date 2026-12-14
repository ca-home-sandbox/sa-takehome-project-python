# Stripe Press — E-Commerce Checkout Integration

A lightweight Python (Flask) storefront application which demonstrates an end-to-end online payment flow using **Stripe PaymentIntents** and the **Stripe Payment Element** for a user to complete a book purchase using their preferred payment method.

---

## 1. Setup, Configuration & Running Locally

### Prerequisites
* Make sure you have the latest version of **Python 3.9+**
* Sign-up for a free [Stripe Sandbox](https://dashboard.stripe.com) using it in **Test Mode**

### Installation & Launch
1. **Clone the repository and navigate to the project directory:**
   ```bash
   git clone https://github.com/ca-home-sandbox/sa-takehome-project-python
   cd sa-takehome-project-python
   ```

2. **Create and activate a virtual environment (recommended):**
* For simplicity and ease of access you could also use [Github Codespaces](https://github.com/features/codespaces)

   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `sample.env` to `.env` and populate it with your Stripe Test Sandbox API keys from **Developers → API keys**:
   ```bash
   cp sample.env .env
   ```
   ```env
   STRIPE_PUBLISHABLE_KEY=pk_test_...
   STRIPE_SECRET_KEY=sk_test_...
   ```

5. **Run the application:**
   ```bash
   python3 -m flask run --host=0.0.0.0 --port=5000
   ```
   Open `http://localhost:5000` in your browser to browse the catalog and complete a test purchase.

### Testing Scenarios
* **Successful Card Payment:** After selecting the book fromthe main page, proceed to checkout page, enter an email address and use card `4242 4242 4242 4242` with any future expiry date (e.g., `12/28`) and any 3-digit CVC. Application will route to the Success page and display Payment Intent ID.
* **Other Payment Methods:** After selecting the book fromthe main page, proceed to checkout page, enter an email address and select a payment method other than card (E.g. Zip Pay), the applciation will redirect you to the Stripe Testing Page to authorize the payment. Application will route to the Success page and display Payment Intent ID.
* **Declined Card Handling:** After selecting the book from the main page, proceed to checkout page, enter an email address and use card `4000 0000 0000 0002` (or anything other than above) which will verify graceful client-side error messaging without page reloads prompting to enter a valid card.
---

## 2. Solution Architecture & Stripe APIs Used

### Core Stripe APIs & Components
* **`PaymentIntents API` (`stripe.PaymentIntent.create` / `retrieve`):** Manages the full lifecycle of a payment, tracking status transitions (`requires_payment_method` → `succeeded`), attaching book `metadata`, and supporting dynamic payment methods via `automatic_payment_methods={'enabled': True}`.
* **Stripe Payment Element (`Stripe.js` v3):** Embeds a secure, Stripe-hosted iframe inside `/checkout` that dynamically renders cards, digital wallets, and local payment methods while keeping raw card data off the application server (minimizing PCI-DSS scope to SAQ A).

### End-to-End Sequence Flow

```mermaid
sequenceDiagram
    actor Customer
    participant Browser as Browser (Stripe.js)
    participant Server as Flask Backend (app.py)
    participant Stripe as Stripe API

    Customer->>Browser: Selects book on Home Page (/)
    Browser->>Server: GET /checkout?item=1
    Server->>Server: Looks up server-side price (\A$23.00)
    Server->>Stripe: POST /v1/payment_intents (amount, metadata)
    Stripe-->>Server: Returns PaymentIntent (client_secret)
    Server-->>Browser: Renders checkout.html with client_secret & pk_test
    Browser->>Stripe: Mounts Payment Element iframe

    Customer->>Browser: Enters email & card details, clicks Pay
    Browser->>Stripe: stripe.confirmPayment(client_secret)
    Stripe-->>Browser: Redirects to return_url (/success?payment_intent=pi_...)

    Browser->>Server: GET /success?payment_intent=pi_...
    Server->>Stripe: GET /v1/payment_intents/pi_...
    Stripe-->>Server: Returns verified status & amount
    Server-->>Browser: Renders Order Receipt (#SP-... & pi_...)

```

---

## 3. How I Approached the Problem, Docs Used & Challenges

### Approach

I approached this integration the same way I approach customer problems during technical discovery: I mapped out the expected customer journey and looked at gaps that had to be addressed. Partnering with my AI assistant I was able to understand the Stripe PaymentIntents API and how I could use it. Some of the key architecture decisions that I made were to prioritize **security by default**, **minimal PCI compliance overhead** and **clean extensibility** so new capabilities can be layered on without refactoring the core checkout.

Rather than using legacy card-only inputs or trusting pricing passed from the browser, I split responsibilities between the server and client:
* **Server-Side Authority (`app.py`):** Product selection maps strictly to server-side pricing in minor currency units (cents) before creating a `PaymentIntent` with `automatic_payment_methods` enabled.
* **Client-Side Capture (`Payment Element`):** Sensitive payment details are captured directly inside Stripe's hosted iframe (`Stripe.js` v3), keeping the application within the lightest PCI-DSS scope (SAQ A) while supporting cards and wallets dynamically.
* **Dynamic Payment Method Orchestration:** By pairing `automatic_payment_methods={'enabled': True}` (scoped to `AUD`) with the Payment Element, I was able to toggle regional payment methods and BNPL options directly from the Stripe Dashboard without requiring frontend code deployments. Preferred payment methods are important for [increased conversion rates and increasing revenue](https://stripe.com/blog/how-we-tested-the-conversion-impact-of-global-payment-methods)


### Documentation Consulted
* [Stripe Accept a Payment Guide](https://docs.stripe.com/payments/accept-a-payment) — Structured the end-to-end payment lifecycle, server-side `PaymentIntent` creation and `return_url` redirect flow.
* [The Payment Intents API Guide](https://docs.stripe.com/payments/payment-intents) & [Payment Intents API Reference](https://docs.stripe.com/api/payment_intents) — Referenced for `amount`, `currency`, `automatic_payment_methods`, `metadata` and server-side retrieval (`retrieve`).
* [Stripe Payment Element Documentation](https://docs.stripe.com/payments/payment-element) & [Stripe.js Payment Element Reference](https://docs.stripe.com/js/element/payment_element) — Used for mounting the Payment Element iframe and calling `stripe.confirmPayment()` with `receipt_email`.
* [Stripe Testing & Test Card Numbers](https://docs.stripe.com/testing) — Used to validate successful card charges (`4242...`) and declined card error handling (`4000...0002`).
* [`stripe-python` SDK Resource Guide](https://github.com) — Referenced for handling `StripeObject` attributes (`getattr` on `metadata`) and SDK exception classes.



### AI-Assisted Development Workflow
In line with Stripe’s engineering practices and advice given to me, I used an AI assistant as a pair-programming partner to accelerate boilerplate setup, resolve Python/Werkzeug environment conflicts and generate the initial Mermaid sequence diagram syntax. All architectural decisions—such as server-side price validation and receipt UX trade-offs—as well as end-to-end testing and the written documentation in this repository were designed, verified and authored by me.


### Challenges Encountered
1. **Starter Dependency Compatibility:** The starter `requirements.txt` pinned an older Flask release incompatible with `Werkzeug 3.x` (`ImportError: cannot import name 'url_quote' from 'werkzeug.urls'`). Upgrading `flask`, `werkzeug` and `stripe` and re-freezing `requirements.txt` ensured anyone reviewing or cloning the repo can run it cleanly on the first attempt.
2. **`stripe-python` SDK Resource Behavior:** In modern versions of `stripe-python`, nested attributes like `intent.metadata` return a `StripeObject` rather than a standard Python `dict` (raising an error on `.get()`). Consulting the SDK's resource documentation and my AI pair-programmer we switched to `getattr(intent.metadata, 'book_title', ...)` and resolved this.
3. **Receipt Usability vs. Technical Traceability:** A raw `pi_...` string isn't intuitive for a shopper/user, yet full Payment Intent visibility is vital for customer support and reconciliation. I solved this by introducing a short customer-facing order reference (`#SP-...`) alongside the full `pi_...` ID with a one-click copy button.
4. **Currency-to-Payment-Method Eligibility (`AUD` vs. `USD`):** While testing `automatic_payment_methods={'enabled': True}`, additional payment methods enabled in the Dashboard initially did not render when the `PaymentIntent` currency was hardcoded to `usd`. Even with Payment Methods enabled via th Stripe Dashboard it did not render additional payment methods at checkout. I believe it was because my sandbox account is based in Australia (base currency AUD). Updating the `PaymentIntent` currency to `aud` immediately surfaced eligible payment methods dynamically inside the Payment Element without any frontend code changes (except cosmetic $ to A$).


---

## 4. Extending This Application for Production

To evolve this prototype into an enterprise-grade, high-volume storefront, we could introduce a few architectural and feature-led enhancements:


1. **Idempotency & Resilience on Payment Creation:**
   Pass deterministic `idempotency_key` values (tied to a unique cart or checkout session ID) on `PaymentIntent.create` requests so network timeouts or browser retries never result in duplicate charges.
2. **Automated Global Tax & Shipping (`Stripe Tax` + `Address Element`):**
   Enable `automatic_tax={'enabled': True}` on the `PaymentIntent` and embed Stripe's **Address Element** to calculate and collect regional GST/VAT/sales tax dynamically across jurisdictions without maintaining manual tax tables.
3. **Conversion Optimization & Recurring Revenue (`Stripe Billing` & `Customers`):**
   * Create or attach a Stripe **Customer** object (`cus_...`) during checkout to save payment methods (`setup_future_usage`) for frictionless one-click repeat purchases.
   * Layer in **Stripe Billing** to offer a recurring monthly book-club subscription alongside one-off book purchases, plus promotion codes (`allow_promotion_codes`) for marketing campaigns.
4. **Webhooks & Asynchronous Fulfillment Queue:**
   Add a signature-verified `/webhook` endpoint (`stripe.Webhook.construct_event`) listening for `payment_intent.succeeded` and `payment_intent.payment_failed`. Accidents happen at customer's end, they can close their browser or lose connectivity before reaching `/success`, in this case webhooks serve as the authoritative trigger for order fulfillment—decoupled. Would probably need a databse to track status in this case. 
5. **Fraud Prevention & Authorization Optimization (`Stripe Radar` & Adaptive Acceptance):**
   Configure custom **Stripe Radar** rules (e.g., blocking high-risk card country mismatches or velocity spikes) and leverage Stripe's dynamic 3D Secure authentication so legitimate buyers enjoy frictionless checkouts while high-risk transactions are stepped up automatically.
