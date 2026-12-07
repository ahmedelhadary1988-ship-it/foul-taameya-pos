import json
import os
from datetime import datetime

DATA_FILE = "menu_data.json"
SALES_FILE = "sales_log.json"


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def show_menu(data):
    print("\n--- المنيو ---")
    for k, item in data["menu"].items():
        print(f"{k}- {item['name']} ({item['price']} جنيه)")

    print("\n--- الإضافات ---")
    for k, addon in data["addons"].items():
        print(f"{k}- {addon['name']} ({addon['price']} جنيه)")


def show_cart(cart, discount):
    if not cart:
        print("السلة لسه فاضية.")
        return
    print("\n--- السلة الحالية ---")
    sub = 0
    for i, x in enumerate(cart, 1):
        row_total = x["price"] * x["qty"]
        sub += row_total
        print(f"{i}. {x['name']} x{x['qty']} = {row_total} جنيه")
    print(f"الإجمالي: {sub} جنيه")
    if discount > 0:
        print(f"الخصم: {discount} جنيه")
        print(f"الصافي المطلوب: {max(0, sub - discount)} جنيه")


def print_receipt(order_no, cart, sub, discount, total, paid, change):
    print("\n*************************************")
    print(f"فاتورة رقم #{order_no} - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("*************************************")
    for x in cart:
        print(f"{x['name']} x{x['qty']} : {x['price'] * x['qty']} جنيه")
    print("-------------------------------------")
    print(f"الإجمالي: {sub} جنيه")
    if discount > 0:
        print(f"الخصم: -{discount} جنيه")
    print(f"المطلوب دفعه: {total} جنيه")
    print(f"المدفوع: {paid} جنيه")
    print(f"الباقي: {change} جنيه")
    print("*************************************\n")


def cashier_screen(data):
    cart = []
    discount = 0.0
    inv = data["inventory"]

    while True:
        print("\n=== الكاشير ===")
        print("1. عرض المنيو")
        print("2. إضافة صنف للسلة")
        print("3. إضافة (طعمية / سلطة / مخلل)")
        print("4. عرض السلة")
        print("5. مسح صنف من السلة")
        print("6. خصم على الفاتورة")
        print("7. تقفيل الفاتورة وحساب الباقي")
        print("0. رجوع وإلغاء")

        ch = input("اختر رقم: ").strip()

        if ch == "0":
            print("تم إلغاء الفاتورة.")
            return

        elif ch == "1":
            show_menu(data)

        elif ch == "2":
            show_menu(data)
            item_id = input("رقم الصنف: ").strip()
            if item_id not in data["menu"]:
                print("الرقم ده مش موجود في المنيو.")
                continue

            try:
                qty = int(input("الكمية: ").strip() or "1")
            except ValueError:
                print("اكتب رقم صحيح للكمية.")
                continue

            if qty <= 0:
                print("لازم الكمية تكون 1 أو أكتر.")
                continue

            item = data["menu"][item_id]
            ing = item.get("ingredient")
            need = item.get("usage", 1) * qty
            need_bread = qty if "سندوتش" in item["name"] else 0

            if ing and inv.get(ing, 0) < need:
                print(f"خامة ({ing}) مش مكفية في المخزون.")
                continue
            if need_bread and inv.get("bread", 0) < need_bread:
                print("العيش في المخزون مش مكفي.")
                continue

            if ing:
                inv[ing] -= need
            if need_bread:
                inv["bread"] -= need_bread

            cart.append({
                "name": item["name"],
                "price": item["price"],
                "qty": qty,
                "ing": ing,
                "used": need,
                "bread_used": need_bread
            })
            print("تمام، اتضاف للسلة.")

        elif ch == "3":
            show_menu(data)
            add_id = input("رقم الإضافة: ").strip()
            if add_id not in data["addons"]:
                print("الرقم ده مش موجود في الإضافات.")
                continue

            try:
                qty = int(input("الكمية: ").strip() or "1")
            except ValueError:
                print("اكتب رقم صحيح.")
                continue

            if qty <= 0:
                print("الكمية لازم تكون أكبر من صفر.")
                continue

            addon = data["addons"][add_id]
            need_taameya = qty if "طعمية" in addon["name"] else 0
            if need_taameya and inv.get("taameya", 0) < need_taameya:
                print("الطعمية مش مكفية في المخزون.")
                continue
            if need_taameya:
                inv["taameya"] -= need_taameya

            cart.append({
                "name": addon["name"],
                "price": addon["price"],
                "qty": qty,
                "ing": "taameya" if need_taameya else None,
                "used": need_taameya,
                "bread_used": 0
            })
            print("تمام، الإضافة نزلت في السلة.")

        elif ch == "4":
            show_cart(cart, discount)

        elif ch == "5":
            show_cart(cart, discount)
            if not cart:
                continue
            try:
                idx = int(input("رقم البند اللي عايز تشيله: ").strip())
            except ValueError:
                print("اكتب رقم صحيح.")
                continue

            if 1 <= idx <= len(cart):
                removed = cart.pop(idx - 1)
                if removed["ing"] and removed["used"] > 0:
                    inv[removed["ing"]] = inv.get(removed["ing"], 0) + removed["used"]
                if removed["bread_used"] > 0:
                    inv["bread"] = inv.get("bread", 0) + removed["bread_used"]
                print("اتشال من السلة ورجع للمخزون.")
            else:
                print("الرقم ده مش في السلة.")

        elif ch == "6":
            if not cart:
                print("السلة فاضية، ضيف حاجة الأول.")
                continue
            sub = sum(x["price"] * x["qty"] for x in cart)
            try:
                disc = float(input("خصم كام جنيه؟ (أو 0 لإلغاء الخصم): ").strip() or "0")
            except ValueError:
                print("اكتب رقم مظبوط.")
                continue
            discount = max(0.0, min(disc, sub))
            print(f"الخصم دلوقتي: {discount} جنيه")

        elif ch == "7":
            if not cart:
                print("السلة فاضية، مفيش فاتورة.")
                continue
            sub = sum(x["price"] * x["qty"] for x in cart)
            discount = min(discount, sub)
            total = sub - discount

            try:
                paid = float(input(f"الزبون دفع كام؟ (المطلوب {total} جنيه): ").strip())
            except ValueError:
                print("اكتب مبلغ صحيح.")
                continue

            if paid < total:
                print(f"الفلوس كده ناقصة {total - paid} جنيه.")
                continue

            change = round(paid - total, 2)
            logs = []
            if os.path.exists(SALES_FILE):
                with open(SALES_FILE, "r", encoding="utf-8") as f:
                    logs = json.load(f)
            order_no = 1001 + len(logs)

            print_receipt(order_no, cart, sub, discount, total, paid, change)
            save_data(data)

            logs.append({
                "order_no": order_no,
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "items": [f"{x['name']} x{x['qty']}" for x in cart],
                "total": total,
                "paid": paid,
                "change": change
            })
            with open(SALES_FILE, "w", encoding="utf-8") as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)

            print("الفاتورة اتحفظت والمخزون اتحدث.")
            return


def manage_menu(data):
    print("\n--- إدارة المنيو ---")
    print("1. إضافة صنف جديد")
    print("2. تعديل اسم أو سعر صنف")
    print("3. إضافة إضافة جديدة")
    op = input("اختر: ").strip()

    if op == "1":
        new_id = str(max([int(k) for k in data["menu"].keys() if k.isdigit()] + [0]) + 1)
        name = input("اسم الصنف: ").strip()
        price = float(input("السعر: ").strip())
        ing = input("اسم الخامة في المخزون (أو سيبه فاضي): ").strip()
        usage = int(input("استهلاك الخامة للواحدة (افتراضي 1): ").strip() or "1")
        data["menu"][new_id] = {"name": name, "price": price, "ingredient": ing, "usage": usage}
        save_data(data)
        print("الصنف اتضاف.")

    elif op == "2":
        show_menu(data)
        k = input("رقم الصنف اللي هتعدله: ").strip()
        if k in data["menu"]:
            new_name = input("الاسم الجديد (سيبه فاضي لو مش هتغيره): ").strip()
            new_price = input("السعر الجديد (سيبه فاضي لو مش هتغيره): ").strip()
            if new_name:
                data["menu"][k]["name"] = new_name
            if new_price:
                data["menu"][k]["price"] = float(new_price)
            save_data(data)
            print("التعديل اتحفظ.")

    elif op == "3":
        new_id = str(max([int(k) for k in data["addons"].keys() if k.isdigit()] + [0]) + 1)
        name = input("اسم الإضافة: ").strip()
        price = float(input("السعر: ").strip())
        data["addons"][new_id] = {"name": name, "price": price}
        save_data(data)
        print("الإضافة اتضافت.")


def manage_inventory(data):
    print("\n--- المخزون ---")
    for k, v in data["inventory"].items():
        alert = " [قرب يخلص]" if v <= 15 else ""
        print(f"{k}: {v}{alert}")

    if input("عايز تزود مخزون حاجة؟ (y/n): ").strip().lower() == "y":
        k = input("اسم الخامة: ").strip()
        if k in data["inventory"]:
            qty = int(input("هتزود كام؟: ").strip())
            data["inventory"][k] += qty
            save_data(data)
            print("المخزون اتحدث.")


def show_sales():
    if not os.path.exists(SALES_FILE):
        print("لسه مفيش مبيعات متسجلة.")
        return
    with open(SALES_FILE, "r", encoding="utf-8") as f:
        logs = json.load(f)
    total = sum(x["total"] for x in logs)
    print(f"عدد الفواتير: {len(logs)} | إجمالي المبيعات: {total} جنيه")


def main():
    while True:
        data = load_data()
        print("\n=== نظام مطعم الفول والطعمية ===")
        print("1. شاشة الكاشير")
        print("2. إدارة المنيو والأسعار")
        print("3. المخزون")
        print("4. ملخص المبيعات")
        print("0. خروج")

        c = input("اختيارك: ").strip()
        if c == "1":
            cashier_screen(data)
        elif c == "2":
            manage_menu(data)
        elif c == "3":
            manage_inventory(data)
        elif c == "4":
            show_sales()
        elif c == "0":
            break


if __name__ == "__main__":
    main()
