import os
import stripe

from dotenv import load_dotenv
from flask import Flask, request, render_template, jsonify

load_dotenv()

stripe.api_key = os.getenv('STRIPE_SECRET_KEY')
STRIPE_PUBLISHABLE_KEY = os.getenv('STRIPE_PUBLISHABLE_KEY')

# Handle both older (stripe.error.StripeError) and newer (stripe.StripeError) SDK versions
StripeException = getattr(stripe, 'StripeError', None) or getattr(getattr(stripe, 'error', None), 'StripeError', Exception)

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
        currency='aud',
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

if __name__ == '__main__':
  app.run(port=5000, host='0.0.0.0', debug=True)