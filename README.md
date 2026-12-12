# Stripe Press — E-Commerce Checkout Integration

A lightweight Python (Flask) storefront demonstrating a secure, end-to-end online payment flow using **Stripe PaymentIntents**, the **Stripe Payment Element**, and asynchronous **Webhooks**.

---

## 1. Setup, Configuration & Running Locally

### Prerequisites
* **Python 3.9+**
* A free [Stripe account](https://stripe.com) with **Test Mode** enabled
* *(Optional)* [Stripe CLI](https://stripe.com) for testing webhook events locally

### Installation & Launch
1. **Clone the repository and navigate into the project directory:**
   ```bash
   git clone <your-repo-url>
   cd sa-takehome-project-python
   ```

2. **Create and activate a virtual environment (recommended):**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `sample.env` to `.env` and populate it with your Stripe Test Mode API keys from **Developers → API keys**:
   ```bash
   cp sample.env .env
   ```
   ```env
   STRIPE_PUBLISHABLE_KEY=pk_test_...
   STRIPE_SECRET_KEY=sk_test_...
   STRIPE_WEBHOOK_SECRET=whsec_...
   ```

5. **Run the application:**
   ```bash
   python3 -m flask run --host=0.0.0.0 --port=5000
   ```
   Open `http://localhost:5000` in your browser to browse the catalog and complete a test purchase.

### Testing Scenarios
* **Successful Card Payment:** Use card `4242 4242 4242 4242` with any future expiry date (e.g., `12/28`) and any 3-digit CVC.
* **Declined Card Handling:** Use card `4000 0000 0000 0002` to verify graceful client-side error messaging without page reloads.
* **Webhook Verification (Optional):** Run `stripe listen --forward-to localhost:5000/webhook`, copy the generated `whsec_...` secret into `.env`, and trigger a test event with `stripe trigger payment_intent.succeeded`.

---

## 2. Solution Architecture & Stripe APIs Used

### Core Stripe APIs & Components
* **`PaymentIntents API` (`stripe.PaymentIntent.create` / `retrieve`):** Manages the full lifecycle of a payment, tracking status transitions (`requires_payment_method` → `succeeded`), attaching book `metadata`, and supporting dynamic payment methods via `automatic_payment_methods={'enabled': True}`.
* **Stripe Payment Element (`Stripe.js` v3):** Embeds a secure, Stripe-hosted iframe inside `/checkout` that dynamically renders cards, digital wallets, and local payment methods while keeping raw card data off the application server (minimizing PCI-DSS scope to SAQ A).
* **Webhooks (`stripe.Webhook.construct_event`):** Provides a server-to-server `/webhook` endpoint that cryptographically verifies the `Stripe-Signature` header and processes `payment_intent.succeeded` and `payment_intent.payment_failed` events asynchronously.

### End-to-End Sequence Flow

```mermaid
sequenceDiagram
    actor Customer
    participant Browser as Browser (Stripe.js)
    participant Server as Flask Backend (app.py)
    participant Stripe as Stripe API

    Customer->>Browser: Selects book on Home Page (/)
    Browser->>Server: GET /checkout?item=1
    Server->>Server: Looks up server-side price (\$23.00)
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

    Stripe--)Server: POST /webhook (payment_intent.succeeded)
    Server->>Server: Verifies Stripe-Signature & logs fulfillment event
    Server-->>Stripe: HTTP 200 OK
```

---

## 3. How I Approached the Problem, Docs Used & Challenges

### Approach
I approached this integration the same way I advise enterprise platforms during technical discovery: prioritize **security by default**, **minimal PCI compliance overhead**, and **clean extensibility** so new capabilities can be layered on without refactoring the core checkout.

Rather than using legacy card-only inputs or trusting pricing passed from the browser, I split responsibilities cleanly between the server and client:
* **Server-Side Authority (`app.py`):** Product selection maps strictly to server-side pricing in minor currency units (cents) before creating a `PaymentIntent` with `automatic_payment_methods` enabled.
* **Client-Side Capture (`Payment Element`):** Sensitive payment details are captured directly inside Stripe's hosted iframe (`Stripe.js` v3), keeping the application within the lightest PCI-DSS scope (SAQ A) while supporting cards and wallets dynamically.
* **Dual Confirmation Path:** While `/success` verifies the `PaymentIntent` directly via API to render an immediate receipt, I also added a signature-verified `/webhook` endpoint (`payment_intent.succeeded` / `payment_intent.payment_failed`) to establish the asynchronous backbone required for reliable fulfillment.

### Documentation Consulted
* [Stripe Accept a Payment Guide (Custom Payment Flow)](https://stripe.com) — Structured the `PaymentIntent` lifecycle (`client_secret` handoff and `stripe.confirmPayment` redirect flow).
* [Stripe Payment Element & Testing Docs](https://stripe.com) — Referenced for mounting the Payment Element, passing `receipt_email`, and validating both successful (`4242...`) and declined (`4000...0002`) test card scenarios.
* [Stripe Webhooks & `stripe-python` SDK Reference](https://github.com) — Used to implement `Stripe-Signature` verification and align with modern `stripe-python` resource object conventions.

### AI-Assisted Development Workflow
In line with Stripe’s engineering practices, I used an AI assistant as a pair-programming partner to accelerate boilerplate setup, resolve Python/Werkzeug environment conflicts, and generate the initial Mermaid sequence diagram syntax. All architectural decisions—such as server-side price validation, dual redirect/webhook confirmation, and receipt UX trade-offs—as well as end-to-end testing and the written documentation in this repository were designed, verified, and authored by me.


### Challenges Encountered
1. **Starter Dependency Compatibility:** The starter `requirements.txt` pinned an older Flask release incompatible with `Werkzeug 3.x` (`ImportError: cannot import name 'url_quote' from 'werkzeug.urls'`). Upgrading `flask`, `werkzeug`, and `stripe` and re-freezing `requirements.txt` ensured anyone reviewing or cloning the repo can run it cleanly on the first attempt.
2. **`stripe-python` SDK Resource Behavior:** In modern versions of `stripe-python`, nested attributes like `intent.metadata` return a `StripeObject` rather than a standard Python `dict` (raising an error on `.get()`). Consulting the SDK's resource documentation and switching to `getattr(intent.metadata, 'book_title', ...)` resolved this cleanly.
3. **Receipt Usability vs. Technical Traceability:** A raw `pi_...` string isn't intuitive for a shopper, yet full Payment Intent visibility is vital for customer support and reconciliation. I solved this by introducing a short customer-facing order reference (`#SP-...`) alongside the full `pi_...` ID with a one-click copy button.

---

## 4. Extending This Application for Production

To evolve this prototype into an enterprise-grade, high-volume storefront, I would introduce five architectural enhancements:

1. **Idempotency & Resilience on Payment Creation:**
   Pass deterministic `idempotency_key` values (tied to a unique cart or checkout session ID) on `PaymentIntent.create` requests so network timeouts or browser retries never result in duplicate charges.
2. **Database Persistence & Asynchronous Fulfillment Queue:**
   Replace the hardcoded catalog with a relational database (e.g., PostgreSQL) tracking explicit order state transitions (`created` → `processing` → `paid` → `fulfilled`). Decouple the `/webhook` receiver from downstream business logic using a message queue (e.g., Redis/Celery or AWS SQS) so webhook acknowledgments (`200 OK`) stay fast and fulfillment jobs retry safely on transient failures.
3. **Automated Global Tax & Shipping (`Stripe Tax` + `Address Element`):**
   Enable `automatic_tax={'enabled': True}` on the `PaymentIntent` and embed Stripe's **Address Element** to calculate and collect regional GST/VAT/sales tax dynamically across jurisdictions without maintaining manual tax tables.
4. **Conversion Optimization & Recurring Revenue (`Stripe Billing` & `Customers`):**
   * Create or attach a Stripe **Customer** object (`cus_...`) during checkout to save payment methods (`setup_future_usage`) for frictionless one-click repeat purchases.
   * Layer in **Stripe Billing** to offer a recurring monthly book-club subscription alongside one-off book purchases, plus promotion codes (`allow_promotion_codes`) for marketing campaigns.
5. **Fraud Prevention & Authorization Optimization (`Stripe Radar` & Adaptive Acceptance):**
   Configure custom **Stripe Radar** rules (e.g., blocking high-risk card country mismatches or velocity spikes) and leverage Stripe's dynamic 3D Secure authentication so legitimate buyers enjoy frictionless checkouts while high-risk transactions are stepped up automatically.
