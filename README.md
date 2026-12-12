# Stripe Press — E-Commerce Checkout Integration
A lightweight Python (Flask) storefront web application demonstrating a secure, end-to-end online payment flow using **Stripe PaymentIntents**, the **Stripe Payment Element**, and asynchronous **Webhooks**.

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

### Key Architectural Decisions
* **Server-Side Price Integrity:** Product prices are resolved strictly on the backend from the `item` identifier rather than accepted from query strings or hidden form inputs, preventing client-side price tampering.
* **Dual Confirmation Path (Redirect + Webhook):** While `/success` retrieves the `PaymentIntent` to give the customer immediate visual confirmation, `/webhook` serves as the reliable back-end trigger for fulfillment—ensuring orders are captured even if a customer closes their browser mid-redirect.
* **Balanced Receipt UX:** On `/success`, the receipt surfaces a short, human-readable order reference (`#SP-...`) alongside the full `pi_...` Payment Intent ID (with a one-click copy button) so customers have a clean reference while support teams retain full transaction traceability.

---

## 3. Approach, Documentation & Challenges

### Approach & Resources Used
I approached this build with two priorities: **security by default** and **extensibility** so additional Stripe capabilities (such as tax, coupons, or subscriptions) can be layered in cleanly. Primary documentation consulted:
* [Stripe Accept a Payment Guide (Custom Payment Flow)](https://stripe.com)
* [Stripe Payment Element Reference](https://stripe.com)
* [Stripe Webhooks & Signature Verification Guide](https://stripe.com)
* [Stripe-Python SDK Documentation](https://github.com)

### Challenges Encountered
1. **Starter Dependency Compatibility:** The starter `requirements.txt` pinned an older Flask release incompatible with modern `Werkzeug 3.x` (`ImportError: cannot import name 'url_quote'`). Upgrading `flask`, `werkzeug`, and `stripe` and re-freezing `requirements.txt` ensured clean reproducibility.
2. **`stripe-python` SDK Resource Access:** In modern `stripe-python` versions, nested attributes like `intent.metadata` return a `StripeObject` rather than a native Python `dict` (raising an error on `.get()`). Inspecting the SDK's resource handling docs and switching to `getattr(intent.metadata, 'book_title', ...)` resolved this cleanly.

---

## 4. Extending This Application for Production

To evolve this prototype into a production-ready enterprise storefront, I would introduce the following enhancements:

* **Idempotency Keys:** Pass a deterministic `idempotency_key` (tied to the user's cart/session ID) when calling `stripe.PaymentIntent.create` to eliminate duplicate charges during network retries or page refreshes.
* **Persistent Order State & Asynchronous Queue:** Store order records in a relational database (e.g., PostgreSQL) with state transitions (`pending` → `paid` → `fulfilled`), and process incoming webhook events via a background worker queue (e.g., Celery/Redis) for resilient downstream fulfillment and email delivery.
* **Stripe Tax & Shipping:** Enable `automatic_tax={'enabled': True}` and collect shipping addresses inside the Payment Element (`Address Element`) to automate global GST/VAT/sales tax calculation and compliance.
* **Checkout Conversion & Retention:**
  * Add **Stripe Billing** to support a recurring monthly book-club subscription alongside one-time purchases.
  * Configure **Stripe Radar** rules and 3D Secure authentication thresholds to balance fraud protection with high authorization rates.
  * Add promotion codes (`allow_promotion_codes`) and Stripe **Customer** objects to enable saved payment methods for repeat buyers.
