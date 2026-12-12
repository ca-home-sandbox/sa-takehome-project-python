import os
import stripe

from dotenv import load_dotenv
from flask import Flask, request, render_template, jsonify

load_dotenv()

stripe.api_key = os.getenv('STRIPE_SECRET_KEY')
STRIPE_PUBLISHABLE_KEY = os.getenv('STRIPE_PUBLISHABLE_KEY')
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET')

app = Flask(__name__,
  static_url_path='',
  template_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "views"),
  static_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "public"))

# Home route
@app.route('/', methods=['GET'])
def index():
  return render_template('index.html')

# Checkout route
@app.route('/checkout', methods=['GET'])
def checkout():
  # Just hardcoding amounts here to avoid using a database
  item = request.args.get('item')
  title = None
  amount = None
  error = None
  client_secret = None


  if item == '1':
    title = 'The Art of Doing Science and Engineering'
    amount = 2300
  elif item == '2':
    title = 'The Making of Prince of Persia: Journals 1985-1993'
    amount = 2500
  elif item == '3':
    title = 'Working in Public: The Making and Maintenance of Open Source'
    amount = 2800
  else:
    # Included in layout view, feel free to assign error
    error = 'No item selected'

     # Create a PaymentIntent on the server when a valid book is selected
  if amount and not error:
    try:
      intent = stripe.PaymentIntent.create(
        amount=amount,
        currency='usd',
        automatic_payment_methods={'enabled': True},
        metadata={'book_id': item, 'book_title': title}
      )
      client_secret = intent.client_secret
    except stripe.error.StripeError as e:
      error = e.user_message or 'Unable to initialize payment.'

  return render_template(
    'checkout.html',
    title=title,
    amount=amount,
    error=error,
    client_secret=client_secret,
    publishable_key=STRIPE_PUBLISHABLE_KEY
  )

# Success route
@app.route('/success', methods=['GET'])
def success():
  payment_intent_id = request.args.get('payment_intent')
  error = None
  amount_display = None
  currency = None
  status = None
  book_title = None

  if not payment_intent_id:
    error = 'No PaymentIntent ID provided.'
  else:
    try:
      intent = stripe.PaymentIntent.retrieve(payment_intent_id)
      amount_display = f"{intent.amount / 100:.2f}"
      currency = intent.currency.upper()
      status = intent.status
      book_title = getattr(intent.metadata, 'book_title', 'Book Purchase')
    except stripe.error.StripeError as e:
      error = e.user_message or 'Unable to retrieve payment details.'

  return render_template(
    'success.html',
    error=error,
    payment_intent_id=payment_intent_id,
    amount_display=amount_display,
    currency=currency,
    status=status,
    book_title=book_title
  )

# Webhook route for asynchronous event handling
@app.route('/webhook', methods=['POST'])
def webhook():
  payload = request.get_data()
  sig_header = request.headers.get('Stripe-Signature')

  if not STRIPE_WEBHOOK_SECRET:
    app.logger.warning('STRIPE_WEBHOOK_SECRET not set; skipping signature verification.')
    return jsonify({'status': 'webhook secret not configured'}), 400

  try:
    event = stripe.Webhook.construct_event(
      payload, sig_header, STRIPE_WEBHOOK_SECRET
    )
  except ValueError:
    # Invalid payload
    return jsonify({'error': 'Invalid payload'}), 400
  except stripe.error.SignatureVerificationError if hasattr(stripe, 'error') else stripe.SignatureVerificationError:
    # Invalid signature
    return jsonify({'error': 'Invalid signature'}), 400

  # Handle key payment lifecycle events
  if event['type'] == 'payment_intent.succeeded':
    payment_intent = event['data']['object']
    app.logger.info(
      f"[Webhook] Payment succeeded: {payment_intent['id']} | Amount: {payment_intent['amount']} {payment_intent['currency'].upper()}"
    )
    # Production extension: trigger digital book fulfillment / update order database here

  elif event['type'] == 'payment_intent.payment_failed':
    payment_intent = event['data']['object']
    app.logger.warning(
      f"[Webhook] Payment failed: {payment_intent['id']}"
    )

  return jsonify({'status': 'success'}), 200


if __name__ == '__main__':
  app.run(port=5000, host='0.0.0.0', debug=True)