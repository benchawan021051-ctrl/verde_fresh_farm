
from flask import Flask, render_template, request, redirect, url_for, session, flash
import pymysql
from decimal import Decimal, InvalidOperation
from datetime import datetime
import secrets
import os
from uuid import uuid4
from functools import wraps
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "verde_secret_key"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "verde_fresh_from_farm",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def connect_db():
    return pymysql.connect(**DB_CONFIG)


def save_product_image(file):
    if not file or not file.filename:
        return None

    filename = secure_filename(file.filename)
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("รองรับเฉพาะไฟล์ JPG, JPEG, PNG และ WEBP")

    image_folder = os.path.join(app.root_path, "static", "images")
    os.makedirs(image_folder, exist_ok=True)

    new_filename = f"{uuid4().hex}.{extension}"
    file_path = os.path.join(image_folder, new_filename)
    file.save(file_path)

    return new_filename


def delete_product_image(filename):
    if not filename:
        return

    image_folder = os.path.join(app.root_path, "static", "images")
    file_path = os.path.join(image_folder, filename)

    if os.path.isfile(file_path):
        os.remove(file_path)


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_id"):
            flash("กรุณาเข้าสู่ระบบผู้ดูแลก่อน")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def customer_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("customer_id"):
            flash("กรุณาเข้าสู่ระบบก่อนสั่งซื้อสินค้า")
            return redirect(url_for("customer_login"))
        return f(*args, **kwargs)
    return decorated_function


def get_logged_in_customer():
    customer_id = session.get("customer_id")

    if not customer_id:
        return None

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT id, full_name, phone, address, username FROM customers WHERE id = %s",
                (customer_id,)
            )
            return cursor.fetchone()
    finally:
        db.close()


def get_cart():
    return session.get("cart", {})


def get_cart_count():
    cart = get_cart()
    return len(cart)


def get_integer_quantity(value):
    try:
        quantity = Decimal(str(value))

        if quantity <= 0 or quantity != quantity.to_integral_value():
            return None

        return int(quantity)

    except (InvalidOperation, TypeError, ValueError):
        return None


def get_nonnegative_integer(value):
    try:
        quantity = Decimal(str(value))

        if quantity < 0 or quantity != quantity.to_integral_value():
            return None

        return int(quantity)

    except (InvalidOperation, TypeError, ValueError):
        return None


@app.route("/customer/register", methods=["GET", "POST"])
def customer_register():
    if session.get("customer_id"):
        return redirect(url_for("home"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([full_name, phone, address, username, password, confirm_password]):
            flash("กรุณากรอกข้อมูลให้ครบถ้วน")
            return redirect(url_for("customer_register"))

        if not phone.isdigit() or len(phone) not in (9, 10):
            flash("กรุณากรอกเบอร์โทรศัพท์ให้ถูกต้อง")
            return redirect(url_for("customer_register"))

        if len(username) < 4:
            flash("ชื่อผู้ใช้ต้องมีอย่างน้อย 4 ตัวอักษร")
            return redirect(url_for("customer_register"))

        if len(password) < 6:
            flash("รหัสผ่านต้องมีอย่างน้อย 6 ตัวอักษร")
            return redirect(url_for("customer_register"))

        if password != confirm_password:
            flash("รหัสผ่านและการยืนยันรหัสผ่านไม่ตรงกัน")
            return redirect(url_for("customer_register"))

        password_hash = generate_password_hash(password)
        db = connect_db()

        try:
            with db.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO customers (
                        full_name,
                        phone,
                        address,
                        username,
                        password_hash
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (full_name, phone, address, username, password_hash)
                )

            db.commit()
            flash("สมัครสมาชิกเรียบร้อยแล้ว กรุณาเข้าสู่ระบบ")
            return redirect(url_for("customer_login"))

        except pymysql.err.IntegrityError:
            db.rollback()
            flash("ชื่อผู้ใช้นี้มีผู้ใช้งานแล้ว")

        except Exception as e:
            db.rollback()
            flash("ไม่สามารถสมัครสมาชิกได้: " + str(e))

        finally:
            db.close()

    return render_template("customer_register.html")


@app.route("/customer/login", methods=["GET", "POST"])
def customer_login():
    if session.get("customer_id"):
        if session.get("pending_direct_checkout"):
            return redirect(url_for("direct_checkout"))
        return redirect(url_for("home"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = connect_db()

        try:
            with db.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM customers WHERE username = %s",
                    (username,)
                )
                customer = cursor.fetchone()
        finally:
            db.close()

        if customer and check_password_hash(customer["password_hash"], password):
            session["customer_id"] = customer["id"]
            session["customer_name"] = customer["full_name"]

            if session.get("pending_direct_checkout"):
                return redirect(url_for("direct_checkout"))

            return redirect(url_for("home"))

        flash("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง")

    return render_template("customer_login.html")


@app.route("/customer/profile", methods=["GET", "POST"])
@customer_required
def customer_profile():
    customer = get_logged_in_customer()

    if not customer:
        session.pop("customer_id", None)
        session.pop("customer_name", None)
        flash("ไม่พบข้อมูลสมาชิก กรุณาเข้าสู่ระบบอีกครั้ง")
        return redirect(url_for("customer_login"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not all([full_name, phone, address]):
            flash("กรุณากรอกข้อมูลให้ครบถ้วน")
            return redirect(url_for("customer_profile"))

        if not phone.isdigit() or len(phone) not in (9, 10):
            flash("กรุณากรอกเบอร์โทรศัพท์ให้ถูกต้อง")
            return redirect(url_for("customer_profile"))

        db = connect_db()

        try:
            with db.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE customers
                    SET full_name = %s,
                        phone = %s,
                        address = %s
                    WHERE id = %s
                    """,
                    (
                        full_name,
                        phone,
                        address,
                        session["customer_id"]
                    )
                )

            db.commit()
            session["customer_name"] = full_name
            flash("แก้ไขข้อมูลส่วนตัวเรียบร้อยแล้ว")
            return redirect(url_for("customer_profile"))

        except Exception as e:
            db.rollback()
            flash("ไม่สามารถแก้ไขข้อมูลได้: " + str(e))

        finally:
            db.close()

        customer = get_logged_in_customer()

    return render_template(
        "customer_profile.html",
        customer=customer,
        cart_count=get_cart_count()
    )


@app.route("/customer/logout")
def customer_logout():
    session.pop("customer_id", None)
    session.pop("customer_name", None)
    flash("ออกจากระบบเรียบร้อยแล้ว")
    return redirect(url_for("home"))


@app.route("/")
def home():
    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM products ORDER BY id ASC")
            products = cursor.fetchall()
    finally:
        db.close()

    return render_template(
        "index.html",
        products=products,
        cart_count=get_cart_count()
    )


@app.route("/cart/add", methods=["POST"])
def add_to_cart():
    product_id = request.form.get("product_id")
    quantity_kg = get_integer_quantity(
        request.form.get("quantity_kg", "1")
    )
    action = request.form.get("action", "add")

    if quantity_kg is None:
        flash("กรุณาระบุจำนวนสินค้าเป็นจำนวนเต็มมากกว่า 0")
        return redirect(url_for("home"))

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM products WHERE id = %s",
                (product_id,)
            )
            product = cursor.fetchone()

            if not product:
                flash("ไม่พบสินค้าที่เลือก")
                return redirect(url_for("home"))

            stock = Decimal(str(product["stock_kg"]))

            if quantity_kg > stock:
                flash("สินค้าในสต็อกมีไม่เพียงพอ")
                return redirect(url_for("home"))

            if action == "buy":
                session["pending_direct_checkout"] = {
                    "product_id": product["id"],
                    "quantity_kg": quantity_kg
                }
                session.modified = True

                if not session.get("customer_id"):
                    flash("กรุณาเข้าสู่ระบบก่อนสั่งซื้อสินค้า")
                    return redirect(url_for("customer_login"))

                return redirect(url_for("direct_checkout"))

            cart = get_cart()
            current_quantity = int(
                cart.get(str(product_id), {}).get("quantity_kg", 0)
            )

            new_quantity = current_quantity + quantity_kg

            if new_quantity > stock:
                flash("สินค้าในสต็อกมีไม่เพียงพอ")
                return redirect(url_for("home"))

            cart[str(product_id)] = {
                "quantity_kg": new_quantity
            }

            session["cart"] = cart
            session.modified = True

    finally:
        db.close()

    flash("เพิ่มสินค้าลงตะกร้าแล้ว")
    return redirect(url_for("home"))


@app.route("/cart")
def cart():
    cart_data = get_cart()
    cart_items = []
    grand_total = Decimal("0.00")

    if cart_data:
        db = connect_db()

        try:
            with db.cursor() as cursor:
                for product_id, item in cart_data.items():
                    cursor.execute(
                        "SELECT * FROM products WHERE id = %s",
                        (product_id,)
                    )
                    product = cursor.fetchone()

                    if product:
                        quantity = int(item.get("quantity_kg", 0))
                        price = Decimal(str(product["price_per_kg"]))
                        total = Decimal(quantity) * price

                        product["cart_quantity"] = quantity
                        product["cart_total"] = total
                        product["enough_stock"] = (
                            quantity <= Decimal(str(product["stock_kg"]))
                        )

                        cart_items.append(product)
                        grand_total += total

        finally:
            db.close()

    customer = get_logged_in_customer()

    return render_template(
        "cart.html",
        cart_items=cart_items,
        grand_total=grand_total,
        cart_count=get_cart_count(),
        customer=customer
    )


@app.route("/cart/update", methods=["POST"])
def update_cart():
    product_id = request.form.get("product_id")
    quantity_kg = get_integer_quantity(
        request.form.get("quantity_kg")
    )

    if quantity_kg is None:
        flash("กรุณาระบุจำนวนสินค้าเป็นจำนวนเต็มมากกว่า 0")
        return redirect(url_for("cart"))

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT stock_kg FROM products WHERE id = %s",
                (product_id,)
            )
            product = cursor.fetchone()

            if not product:
                flash("ไม่พบสินค้า")
                return redirect(url_for("cart"))

            if quantity_kg > Decimal(str(product["stock_kg"])):
                flash("จำนวนสินค้าเกินสต็อกที่มีอยู่")
                return redirect(url_for("cart"))

    finally:
        db.close()

    cart_data = get_cart()

    if str(product_id) in cart_data:
        cart_data[str(product_id)]["quantity_kg"] = quantity_kg
        session["cart"] = cart_data
        session.modified = True

    flash("แก้ไขจำนวนสินค้าแล้ว")
    return redirect(url_for("cart"))


@app.route("/cart/remove", methods=["POST"])
def remove_from_cart():
    product_id = request.form.get("product_id")
    cart_data = get_cart()

    if str(product_id) in cart_data:
        del cart_data[str(product_id)]
        session["cart"] = cart_data
        session.modified = True

    flash("ลบสินค้าออกจากตะกร้าแล้ว")
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["POST"])
@customer_required
def checkout():
    cart_data = get_cart()

    if not cart_data:
        flash("ไม่มีสินค้าในตะกร้า")
        return redirect(url_for("cart"))

    customer = get_logged_in_customer()

    if not customer:
        session.pop("customer_id", None)
        session.pop("customer_name", None)
        flash("ไม่พบข้อมูลสมาชิก กรุณาเข้าสู่ระบบอีกครั้ง")
        return redirect(url_for("customer_login"))

    customer_name = customer["full_name"]
    customer_phone = customer["phone"]
    customer_address = customer["address"]

    if not customer_name or not customer_phone or not customer_address:
        flash("กรุณาตรวจสอบข้อมูลสมาชิกให้ครบถ้วน")
        return redirect(url_for("cart"))

    if not customer_phone.isdigit() or len(customer_phone) not in (9, 10):
        flash("กรุณาตรวจสอบเบอร์โทรศัพท์ในข้อมูลสมาชิก")
        return redirect(url_for("cart"))

    order_code = (
        "VD" + datetime.now().strftime("%Y%m%d")
        + secrets.token_hex(3).upper()
    )

    db = connect_db()

    try:
        with db.cursor() as cursor:
            order_items = []

            for product_id, item in cart_data.items():
                cursor.execute(
                    "SELECT * FROM products WHERE id = %s FOR UPDATE",
                    (product_id,)
                )
                product = cursor.fetchone()

                if not product:
                    raise Exception("ไม่พบสินค้าในระบบ")

                quantity = get_integer_quantity(
                    item.get("quantity_kg", 0)
                )

                if quantity is None:
                    raise Exception("จำนวนสินค้าต้องเป็นจำนวนเต็มมากกว่า 0")

                stock = Decimal(str(product["stock_kg"]))
                price = Decimal(str(product["price_per_kg"]))

                if quantity > stock:
                    raise Exception(
                        f"สินค้า {product['name']} มีจำนวนไม่เพียงพอ"
                    )

                total = Decimal(quantity) * price

                order_items.append({
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "quantity_kg": quantity,
                    "price_per_kg": price,
                    "total_amount": total
                })

            for item in order_items:
                cursor.execute(
                    """
                    INSERT INTO orders (
                        order_code,
                        customer_name,
                        customer_phone,
                        customer_address,
                        product_id,
                        product_name,
                        quantity_kg,
                        price_per_kg,
                        total_amount,
                        created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        order_code,
                        customer_name,
                        customer_phone,
                        customer_address,
                        item["product_id"],
                        item["product_name"],
                        item["quantity_kg"],
                        item["price_per_kg"],
                        item["total_amount"],
                        datetime.now()
                    )
                )

                cursor.execute(
                    """
                    UPDATE products
                    SET stock_kg = stock_kg - %s
                    WHERE id = %s
                    """,
                    (item["quantity_kg"], item["product_id"])
                )

        db.commit()
        session.pop("cart", None)

        return redirect(url_for("receipt", order_code=order_code))

    except Exception as e:
        db.rollback()
        flash(str(e))
        return redirect(url_for("cart"))

    finally:
        db.close()


@app.route("/checkout/direct", methods=["GET"])
def direct_checkout():
    if not session.get("customer_id"):
        flash("กรุณาเข้าสู่ระบบก่อนสั่งซื้อสินค้า")
        return redirect(url_for("customer_login"))

    pending = session.get("pending_direct_checkout")

    if not pending:
        flash("ไม่พบรายการสินค้าที่ต้องการสั่งซื้อ")
        return redirect(url_for("home"))

    quantity_kg = get_integer_quantity(pending.get("quantity_kg"))

    if quantity_kg is None:
        session.pop("pending_direct_checkout", None)
        flash("จำนวนสินค้าไม่ถูกต้อง")
        return redirect(url_for("home"))

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM products WHERE id = %s",
                (pending.get("product_id"),)
            )
            product = cursor.fetchone()
    finally:
        db.close()

    if not product:
        session.pop("pending_direct_checkout", None)
        flash("ไม่พบสินค้าที่เลือก")
        return redirect(url_for("home"))

    if quantity_kg > Decimal(str(product["stock_kg"])):
        session.pop("pending_direct_checkout", None)
        flash("สินค้าในสต็อกมีไม่เพียงพอ")
        return redirect(url_for("home"))

    customer = get_logged_in_customer()

    if not customer:
        session.pop("customer_id", None)
        session.pop("customer_name", None)
        flash("ไม่พบข้อมูลสมาชิก กรุณาเข้าสู่ระบบอีกครั้ง")
        return redirect(url_for("customer_login"))

    price = Decimal(str(product["price_per_kg"]))
    grand_total = Decimal(quantity_kg) * price

    return render_template(
        "checkout_direct.html",
        product=product,
        quantity_kg=quantity_kg,
        grand_total=grand_total,
        cart_count=get_cart_count(),
        customer=customer
    )


@app.route("/checkout/direct", methods=["POST"])
@customer_required
def confirm_direct_checkout():
    pending = session.get("pending_direct_checkout")

    product_id = request.form.get("product_id")
    quantity_kg = get_integer_quantity(
        request.form.get("quantity_kg", "")
    )

    if quantity_kg is None:
        flash("กรุณาระบุจำนวนสินค้าเป็นจำนวนเต็มมากกว่า 0")
        return redirect(url_for("direct_checkout"))

    if pending:
        if str(pending.get("product_id")) != str(product_id):
            flash("รายการสินค้าที่เลือกไม่ถูกต้อง")
            return redirect(url_for("home"))

        if int(pending.get("quantity_kg", 0)) != quantity_kg:
            flash("จำนวนสินค้าที่เลือกไม่ถูกต้อง")
            return redirect(url_for("direct_checkout"))

    customer = get_logged_in_customer()

    if not customer:
        session.pop("customer_id", None)
        session.pop("customer_name", None)
        flash("ไม่พบข้อมูลสมาชิก กรุณาเข้าสู่ระบบอีกครั้ง")
        return redirect(url_for("customer_login"))

    customer_name = customer["full_name"]
    customer_phone = customer["phone"]
    customer_address = customer["address"]

    if not customer_name or not customer_phone or not customer_address:
        flash("กรุณาตรวจสอบข้อมูลสมาชิกให้ครบถ้วน")
        return redirect(url_for("direct_checkout"))

    if not customer_phone.isdigit() or len(customer_phone) not in (9, 10):
        flash("กรุณาตรวจสอบเบอร์โทรศัพท์ในข้อมูลสมาชิก")
        return redirect(url_for("direct_checkout"))

    order_code = (
        "VD" + datetime.now().strftime("%Y%m%d")
        + secrets.token_hex(3).upper()
    )

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM products WHERE id = %s FOR UPDATE",
                (product_id,)
            )
            product = cursor.fetchone()

            if not product:
                raise Exception("ไม่พบสินค้าในระบบ")

            stock = Decimal(str(product["stock_kg"]))
            price = Decimal(str(product["price_per_kg"]))

            if quantity_kg > stock:
                raise Exception("สินค้าในสต็อกมีไม่เพียงพอ")

            total = Decimal(quantity_kg) * price

            cursor.execute(
                """
                INSERT INTO orders (
                    order_code,
                    customer_name,
                    customer_phone,
                    customer_address,
                    product_id,
                    product_name,
                    quantity_kg,
                    price_per_kg,
                    total_amount,
                    created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    order_code,
                    customer_name,
                    customer_phone,
                    customer_address,
                    product["id"],
                    product["name"],
                    quantity_kg,
                    price,
                    total,
                    datetime.now()
                )
            )

            cursor.execute(
                """
                UPDATE products
                SET stock_kg = stock_kg - %s
                WHERE id = %s
                """,
                (quantity_kg, product_id)
            )

        db.commit()
        session.pop("pending_direct_checkout", None)

    except Exception as e:
        db.rollback()
        flash(str(e))
        return redirect(url_for("direct_checkout"))

    finally:
        db.close()

    return redirect(url_for("receipt", order_code=order_code))


@app.route("/receipt/<order_code>")
@customer_required
def receipt(order_code):
    customer = get_logged_in_customer()

    if not customer:
        session.pop("customer_id", None)
        session.pop("customer_name", None)
        flash("กรุณาเข้าสู่ระบบอีกครั้ง")
        return redirect(url_for("customer_login"))

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT *
                FROM orders
                WHERE order_code = %s
                AND customer_phone = %s
                ORDER BY id ASC
                """,
                (order_code, customer["phone"])
            )
            order_items = cursor.fetchall()

    finally:
        db.close()

    if not order_items:
        flash("ไม่พบใบเสร็จหรือคุณไม่มีสิทธิ์เข้าถึงรายการนี้")
        return redirect(url_for("home"))

    order = order_items[0]

    grand_total = sum(
        (Decimal(str(item["total_amount"])) for item in order_items),
        Decimal("0.00")
    )

    return render_template(
        "receipt.html",
        order=order,
        order_items=order_items,
        grand_total=grand_total,
        cart_count=get_cart_count()
    )


@app.route("/customer/order-history")
@customer_required
def customer_order_history():
    customer = get_logged_in_customer()

    if not customer:
        session.pop("customer_id", None)
        session.pop("customer_name", None)
        flash("กรุณาเข้าสู่ระบบอีกครั้ง")
        return redirect(url_for("customer_login"))

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    order_code,
                    MIN(created_at) AS created_at,
                    SUM(total_amount) AS grand_total,
                    COUNT(*) AS item_count
                FROM orders
                WHERE customer_phone = %s
                AND order_code IS NOT NULL
                AND TRIM(order_code) <> ''
                GROUP BY order_code
                ORDER BY MIN(created_at) DESC
                """,
                (customer["phone"],)
            )
            orders = cursor.fetchall()
    finally:
        db.close()

    return render_template(
        "customer_order_history.html",
        orders=orders,
        cart_count=get_cart_count()
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_id"):
        return redirect(url_for("admin"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = connect_db()

        try:
            with db.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM admins WHERE username = %s",
                    (username,)
                )
                admin_user = cursor.fetchone()
        finally:
            db.close()

        if admin_user and check_password_hash(
            admin_user["password_hash"], password
        ):
            session["admin_id"] = admin_user["id"]
            session["admin_username"] = admin_user["username"]
            return redirect(url_for("admin"))

        flash("ชื่อผู้ใช้งานหรือรหัสผ่านไม่ถูกต้อง")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    flash("ออกจากระบบเรียบร้อยแล้ว")
    return redirect(url_for("login"))


@app.route("/admin/order-history")
@admin_required
def order_history():
    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    order_code,
                    customer_name,
                    customer_phone,
                    customer_address,
                    MIN(created_at) AS created_at,
                    COUNT(*) AS total_items,
                    SUM(quantity_kg) AS total_quantity,
                    SUM(total_amount) AS grand_total
                FROM orders
                WHERE order_code IS NOT NULL
                AND TRIM(order_code) <> ''
                GROUP BY
                    order_code,
                    customer_name,
                    customer_phone,
                    customer_address
                ORDER BY MIN(created_at) DESC
                """
            )
            orders = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    COUNT(DISTINCT order_code) AS total_orders,
                    COALESCE(SUM(total_amount), 0) AS total_sales
                FROM orders
                WHERE order_code IS NOT NULL
                AND TRIM(order_code) <> ''
                """
            )
            summary = cursor.fetchone()

    finally:
        db.close()

    return render_template(
        "order_history.html",
        orders=orders,
        summary=summary,
        admin_username=session.get("admin_username")
    )


@app.route("/admin/order-history/<order_code>")
@admin_required
def order_detail(order_code):
    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT *
                FROM orders
                WHERE order_code = %s
                ORDER BY id ASC
                """,
                (order_code,)
            )
            order_items = cursor.fetchall()

    finally:
        db.close()

    if not order_items:
        flash("ไม่พบข้อมูลคำสั่งซื้อ")
        return redirect(url_for("order_history"))

    order = order_items[0]

    grand_total = sum(
        (Decimal(str(item["total_amount"])) for item in order_items),
        Decimal("0.00")
    )

    return render_template(
        "order_detail.html",
        order=order,
        order_items=order_items,
        grand_total=grand_total,
        admin_username=session.get("admin_username")
    )


@app.route("/admin")
@admin_required
def admin():
    db = connect_db()
    current_year = datetime.now().year

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                SELECT *,
                CONCAT(farm_name, ' / ', farm_location) AS farm_display
                FROM products
                ORDER BY id ASC
                """
            )
            products = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    order_code,
                    customer_name,
                    customer_phone,
                    customer_address,
                    MIN(created_at) AS created_at,
                    COUNT(*) AS total_items,
                    SUM(quantity_kg) AS total_quantity,
                    SUM(total_amount) AS grand_total
                FROM orders
                WHERE order_code IS NOT NULL
                AND TRIM(order_code) <> ''
                GROUP BY
                    order_code,
                    customer_name,
                    customer_phone,
                    customer_address
                ORDER BY MIN(created_at) DESC
                LIMIT 10
                """
            )
            orders = cursor.fetchall()

            cursor.execute(
                """
                SELECT COUNT(*) AS total_products
                FROM products
                """
            )
            total_products = cursor.fetchone()["total_products"]

            cursor.execute(
                """
                SELECT COALESCE(SUM(stock_kg), 0) AS total_stock
                FROM products
                """
            )
            total_stock = cursor.fetchone()["total_stock"]

            cursor.execute(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS total_sales
                FROM orders
                """
            )
            total_sales = cursor.fetchone()["total_sales"]

            cursor.execute(
                """
                SELECT COUNT(DISTINCT order_code) AS total_orders
                FROM orders
                """
            )
            total_orders = cursor.fetchone()["total_orders"]

            cursor.execute(
                """
                SELECT COALESCE(SUM(quantity_kg), 0) AS total_sold
                FROM orders
                """
            )
            total_sold = cursor.fetchone()["total_sold"]

            cursor.execute(
                """
                SELECT *,
                CONCAT(farm_name, ' / ', farm_location) AS farm_display
                FROM products
                WHERE stock_kg <= 0
                ORDER BY id ASC
                """
            )
            low_stock = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    product_id,
                    product_name AS name,
                    COALESCE(SUM(quantity_kg), 0) AS sold
                FROM orders
                GROUP BY product_id, product_name
                ORDER BY sold DESC
                LIMIT 5
                """
            )
            top_products = cursor.fetchall()

            cursor.execute(
                """
                SELECT
                    DATE_FORMAT(created_at, '%%Y-%%m') AS month_key,
                    COALESCE(SUM(total_amount), 0) AS monthly_sales
                FROM orders
                WHERE created_at >= %s
                AND created_at < %s
                GROUP BY DATE_FORMAT(created_at, '%%Y-%%m')
                ORDER BY month_key ASC
                """,
                (
                    datetime(current_year, 1, 1),
                    datetime(current_year + 1, 1, 1)
                )
            )
            monthly_sales = cursor.fetchall()

    finally:
        db.close()

    order_summary = {
        "total_sales": total_sales or 0,
        "total_orders": total_orders or 0,
        "total_sold": total_sold or 0
    }

    product_summary = {
        "total_products": total_products or 0,
        "total_stock": total_stock or 0
    }

    sales_by_month = {
        item["month_key"]: float(item["monthly_sales"] or 0)
        for item in monthly_sales
    }

    chart_labels = [
        "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.",
        "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.",
        "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."
    ]

    chart_data = [
        sales_by_month.get(f"{current_year}-{month:02d}", 0)
        for month in range(1, 13)
    ]

    return render_template(
        "admin.html",
        products=products,
        orders=orders,
        order_summary=order_summary,
        product_summary=product_summary,
        low_stock=low_stock,
        top_products=top_products,
        chart_labels=chart_labels,
        chart_data=chart_data,
        total_products=total_products,
        total_stock=total_stock,
        total_sales=total_sales,
        total_orders=total_orders,
        total_sold=total_sold,
        admin_username=session.get("admin_username")
    )


@app.route("/admin/update-stock", methods=["POST"])
@admin_required
def update_stock():
    product_id = request.form.get("product_id")
    stock_kg = get_nonnegative_integer(
        request.form.get("stock_kg")
    )

    if stock_kg is None:
        flash("กรุณาระบุสต๊อกเป็นจำนวนเต็มตั้งแต่ 0 ขึ้นไป")
        return redirect(url_for("admin"))

    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                """
                UPDATE products
                SET stock_kg = %s
                WHERE id = %s
                """,
                (stock_kg, product_id)
            )

            if cursor.rowcount == 0:
                cursor.execute(
                    "SELECT id FROM products WHERE id = %s",
                    (product_id,)
                )

                if not cursor.fetchone():
                    flash("ไม่พบสินค้าที่ต้องการแก้ไข")
                    return redirect(url_for("admin"))

        db.commit()
        flash("อัปเดตสต๊อกสินค้าเรียบร้อยแล้ว")

    except Exception as e:
        db.rollback()
        flash(str(e))

    finally:
        db.close()

    return redirect(url_for("admin"))


@app.route("/admin/product/add", methods=["POST"])
@admin_required
def add_product():
    name = request.form.get("name", "").strip()
    farm_name = request.form.get("farm_name", "").strip()
    farm_location = request.form.get("farm_location", "").strip()
    price_text = request.form.get("price_per_kg", "").strip()
    stock_kg = get_nonnegative_integer(
        request.form.get("stock_kg")
    )

    if not name or not farm_name or not farm_location:
        flash("กรุณากรอกข้อมูลสินค้าให้ครบถ้วน")
        return redirect(url_for("admin"))

    try:
        price_per_kg = Decimal(price_text)

        if price_per_kg <= 0:
            flash("ราคาสินค้าต้องมากกว่า 0")
            return redirect(url_for("admin"))

    except (InvalidOperation, TypeError):
        flash("กรุณาระบุราคาสินค้าให้ถูกต้อง")
        return redirect(url_for("admin"))

    if stock_kg is None:
        flash("กรุณาระบุสต๊อกเป็นจำนวนเต็มตั้งแต่ 0 ขึ้นไป")
        return redirect(url_for("admin"))

    image_file = request.files.get("image")
    image_name = None

    try:
        image_name = save_product_image(image_file)
        db = connect_db()

        try:
            with db.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO products (
                        name,
                        farm_name,
                        farm_location,
                        price_per_kg,
                        stock_kg,
                        image
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        name,
                        farm_name,
                        farm_location,
                        price_per_kg,
                        stock_kg,
                        image_name
                    )
                )

            db.commit()

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

        flash("เพิ่มสินค้าเรียบร้อยแล้ว")

    except ValueError as e:
        flash(str(e))

    except Exception as e:
        if image_name:
            delete_product_image(image_name)

        flash("ไม่สามารถเพิ่มสินค้าได้: " + str(e))

    return redirect(url_for("admin"))


@app.route("/admin/product/edit/<int:product_id>", methods=["POST"])
@admin_required
def edit_product(product_id):
    name = request.form.get("name", "").strip()
    farm_name = request.form.get("farm_name", "").strip()
    farm_location = request.form.get("farm_location", "").strip()
    price_text = request.form.get("price_per_kg", "").strip()
    stock_kg = get_nonnegative_integer(
        request.form.get("stock_kg")
    )

    if not name or not farm_name or not farm_location:
        flash("กรุณากรอกข้อมูลสินค้าให้ครบถ้วน")
        return redirect(url_for("admin"))

    try:
        price_per_kg = Decimal(price_text)

        if price_per_kg <= 0:
            flash("ราคาสินค้าต้องมากกว่า 0")
            return redirect(url_for("admin"))

    except (InvalidOperation, TypeError):
        flash("กรุณาระบุราคาสินค้าให้ถูกต้อง")
        return redirect(url_for("admin"))

    if stock_kg is None:
        flash("กรุณาระบุสต๊อกเป็นจำนวนเต็มตั้งแต่ 0 ขึ้นไป")
        return redirect(url_for("admin"))

    image_file = request.files.get("image")
    new_image = None
    old_image = None

    try:
        db = connect_db()

        try:
            with db.cursor() as cursor:
                cursor.execute(
                    "SELECT image FROM products WHERE id = %s",
                    (product_id,)
                )
                product = cursor.fetchone()

                if not product:
                    flash("ไม่พบสินค้าที่ต้องการแก้ไข")
                    return redirect(url_for("admin"))

                old_image = product.get("image")

                if image_file and image_file.filename:
                    new_image = save_product_image(image_file)

                image_to_save = new_image if new_image else old_image

                cursor.execute(
                    """
                    UPDATE products
                    SET name = %s,
                        farm_name = %s,
                        farm_location = %s,
                        price_per_kg = %s,
                        stock_kg = %s,
                        image = %s
                    WHERE id = %s
                    """,
                    (
                        name,
                        farm_name,
                        farm_location,
                        price_per_kg,
                        stock_kg,
                        image_to_save,
                        product_id
                    )
                )

            db.commit()

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

        if new_image and old_image:
            delete_product_image(old_image)

        flash("แก้ไขข้อมูลสินค้าเรียบร้อยแล้ว")

    except ValueError as e:
        flash(str(e))

    except Exception as e:
        if new_image:
            delete_product_image(new_image)

        flash("ไม่สามารถแก้ไขสินค้าได้: " + str(e))

    return redirect(url_for("admin"))


@app.route("/admin/product/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    db = connect_db()

    try:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT id, name, image FROM products WHERE id = %s",
                (product_id,)
            )
            product = cursor.fetchone()

            if not product:
                flash("ไม่พบสินค้าที่ต้องการลบ")
                return redirect(url_for("admin"))

            cursor.execute(
                """
                SELECT COUNT(*) AS total_orders
                FROM orders
                WHERE product_id = %s
                """,
                (product_id,)
            )
            order_count = cursor.fetchone()["total_orders"]

            if order_count > 0:
                flash(
                    "ไม่สามารถลบสินค้า "
                    + product["name"]
                    + " ได้ เนื่องจากมีประวัติการสั่งซื้อ"
                )
                return redirect(url_for("admin"))

            cursor.execute(
                "DELETE FROM products WHERE id = %s",
                (product_id,)
            )

        db.commit()

        if product.get("image"):
            delete_product_image(product["image"])

        flash("ลบสินค้าเรียบร้อยแล้ว")

    except Exception as e:
        db.rollback()
        flash("ไม่สามารถลบสินค้าได้: " + str(e))

    finally:
        db.close()

    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)
