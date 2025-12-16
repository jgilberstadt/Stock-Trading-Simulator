import os

from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required, lookup, usd

# Configure application
app = Flask(__name__)

# Custom filter
app.jinja_env.filters["usd"] = usd

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///finance.db")


@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():
    """Show portfolio of stocks"""

    sum = 0
    live_symbols = []
    symbols = db.execute("SELECT DISTINCT symbol FROM stocks WHERE user = ?", session['user_id']);
    for row in symbols:
        row["shares"] = db.execute("SELECT SUM(CASE WHEN type = 'Buy' THEN shares WHEN type = 'Sell' THEN -shares END) AS total_shares FROM stocks WHERE user = ? AND symbol = ?", session['user_id'], row["symbol"])[0]["total_shares"]
        if row["shares"] == 0:
            continue
        stock = lookup(row["symbol"]);
        row["name"] = stock["name"];
        row["price"] = stock["price"];
        row["total"] = round(float(row["shares"]) * float(row["price"]), 2);
        live_symbols.append(row)
        sum += row["total"]
    full_cash = db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"]);
    if full_cash:
        cash = full_cash[0]["cash"]
    else:
        cash = 0
    sum += cash
    return render_template("index.html", symbols=live_symbols, cash=round(cash, 2), sum=round(sum, 2))




@app.route("/buy", methods=["GET", "POST"])
@login_required
def buy():
    """Buy shares of stock"""

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
        if not request.form.get("symbol"):
            return apology("must provide stock symbol", 400)

        stock = lookup(request.form.get("symbol"))
        if not stock:
            return apology("stock does not exist", 400)

        try:
            int(request.form.get("shares"))
        except:
            return apology("number of shares not an integer", 400)

        shares = int(request.form.get("shares"))
        if shares <= 0:
            return apology("number of shares not positive", 400)

        cash = float(db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"])[0]["cash"])

        if cash < float(stock["price"]) * shares:
            return apology("Cannot afford number of shares", 403)

        db.execute("INSERT INTO stocks (user, name, symbol, shares, price, type, time) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)", session["user_id"], stock["name"], stock["symbol"], shares, stock["price"], "Buy");
        new_cash = cash - float(stock["price"]) * shares
        db.execute("UPDATE users SET cash = ? WHERE id = ?", new_cash, session["user_id"]);

        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("buy.html")


@app.route("/history")
@login_required
def history():
    """Show history of transactions"""

    stocks = db.execute("SELECT * FROM stocks WHERE user = ?", session["user_id"]);
    print(stocks)

    return render_template("history.html", stocks=stocks)

@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""

    # Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
        # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 403)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide password", 403)

        # Query database for username
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )

        # Ensure username exists and password is correct
        if len(rows) != 1 or not check_password_hash(
            rows[0]["hash"], request.form.get("password")
        ):
            return apology("invalid username and/or password", 403)

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]

        # Redirect user to home page
        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("login.html")


@app.route("/logout")
def logout():
    """Log user out"""

    # Forget any user_id
    session.clear()

    # Redirect user to login form
    return redirect("/")


@app.route("/quote", methods=["GET", "POST"])
@login_required
def quote():
    """Get stock quote."""
    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
        quote = lookup(request.form.get("symbol"))
        print(quote)
        if not quote:
            return apology("symbol doesn't exist", 400)
        return render_template("quoted.html", quote=quote)

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("quote.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""

# Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
    # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 400)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide password", 400)

        # Ensure password confirmation was submitted
        elif not request.form.get("confirmation"):
            return apology("must confirm password", 400)

        # Check that password and password confirmation match
        if request.form.get("password") != request.form.get("confirmation"):
            return apology("passwords do not match", 400)

        try:
            # Insert the username and password into the users database
            db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", request.form.get("username"), generate_password_hash(request.form.get("password")))
        except:
            # Ensure that the username doesn't already exist
            return apology("username already exists", 400)

        # Redirect user to home page
        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("register.html")

@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    """Sell shares of stock"""

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
        if not request.form.get("symbol"):
            return apology("must provide stock symbol", 400)

        stock = lookup(request.form.get("symbol"))
        if not stock:
            return apology("stock does not exist", 400)

        try:
            int(request.form.get("shares"))
        except:
            return apology("number of shares not an integer", 400)

        shares = int(request.form.get("shares"))
        if shares <= 0:
            return apology("number of shares not positive", 400)

        user_shares_full = db.execute("SELECT SUM(CASE WHEN type = 'Buy' THEN shares WHEN type = 'Sell' THEN - shares END) AS total_shares FROM stocks WHERE user = ? AND symbol = ?", session['user_id'], stock["symbol"]);
        if user_shares_full:
            user_shares = user_shares_full[0]["total_shares"]
            if shares > float(user_shares):
                return apology("user does not own that many shares of the stock", 403)
        else:
            return apology("user does not own any shares of the stock", 403)

        cash = float(db.execute("SELECT cash FROM users WHERE id = ?", session["user_id"])[0]["cash"])

        db.execute("INSERT INTO stocks (user, name, symbol, shares, price, type, time) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)", session["user_id"], stock["name"], stock["symbol"], shares, stock["price"], "Sell");
        new_cash = cash + float(stock["price"]) * shares
        db.execute("UPDATE users SET cash = ? WHERE id = ?", new_cash, session["user_id"]);

        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("sell.html")

@app.route("/passwordreset", methods=["GET", "POST"])
def passwordreset():
    """Reset password"""

# Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
    # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 400)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide new password", 400)

        # Ensure password confirmation was submitted
        elif not request.form.get("confirmation"):
            return apology("must confirm new password", 400)

        # Check that password and password confirmation match
        if request.form.get("password") != request.form.get("confirmation"):
            return apology("passwords do not match", 400)

        if db.execute("SELECT * FROM users WHERE username = ?", request.form.get("username")):
            db.execute("UPDATE users SET hash = ? WHERE username = ?", generate_password_hash(request.form.get("password")), request.form.get("username"))
        else:
            return apology("username isn't registered", 400)

        # Redirect user to home page
        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("passwordreset.html")
