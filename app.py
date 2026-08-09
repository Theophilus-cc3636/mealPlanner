from flask import Flask, render_template, request, session, jsonify, redirect, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import sqlite3
import json
import random
app = Flask(__name__)
app.secret_key = "your-very-secret-key-here"

dinner_set = ["MEAT", "VEGETABLE", "STAPLE"]
meal_types = ["LUNCH", "MEAT", "VEGETABLE", "STAPLE", "OTHER"]
mainMenuOptions = ["CREATE MENU PLAN", "ADD MEAL", "REMOVE MEAL", "EDIT MEAL"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

TIME = ["1st", "2nd", "3rd"]
##############################################################################
#LOGIN METHODS
@app.route("/register", methods=["POST", "GET"])
def register():
    if request.method == "GET":
        return render_template("getInfo.html", title="Register", message= request.args.get("mssg"), login=False)
    name = request.form.get("name")
    with get_db() as conn:
        db = conn.cursor()
        db.execute("SELECT username FROM users WHERE username = ?", (name, ))
        if db.fetchone() is None:
            hash = generate_password_hash(name)
            db.execute("INSERT INTO users (username, hash) values (?, ?)", (name, hash))
            return redirect(url_for("homepage"))
        return redirect(url_for("register", mssg = "ERROR: Username already exists"))

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for('login'))
        return f(*args, ** kwargs)
    return decorated_function
@app.route("/login", methods=["POST", "GET"])
def login():
    print("logging in")
    if request.method == "GET":
        return render_template("getInfo.html", title="Login", message = request.args.get("message"), login=False)
    with get_db() as conn:
        db = conn.cursor()
        name = request.form.get("name")
        print(name)
        db.execute("SELECT id, cycle_length FROM users WHERE username  = ?", (name, ))
        temp = db.fetchall()
        if len(temp) != 1:
            return render_template("getInfo.html", title="Login", message="ERROR: USER NOT FOUND", login=False)
        session["user_id"] = temp[0]["id"]
        session["cycle_length"] = temp[0]["cycle_length"]
    return redirect(url_for('homepage'))


@app.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

################################################################
#DATABASE METHODS
def get_db():
    conn = sqlite3.connect("meals.db", timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_meals_from_db(page):
    with get_db() as conn:
        db = conn.cursor()
        if page == "generateMealPlan":
            db.execute("SELECT mealType, name FROM meals WHERE user_id = ?", (session["user_id"], ))
            meals = db.fetchall()
            return meals
        elif page == "homepage":
            db.execute("SELECT * FROM meals WHERE user_id = ?", (session["user_id"], ))
            meals = db.fetchall()
            database  = []
            dish = {}
            for meal in meals:
                for cat in meal.keys():
                    if cat == "name":
                        dish.update({"name" : meal[cat]})
                    elif "filter" in cat and meal[cat] !=  None:
                        filters  = get_filters_from_db("homepage")
                        for filter in filters:
                            if filter["name"]  == meal[cat]:
                                dish.update({cat: filter})
                    elif cat == "availability":
                        dish.update({"availability":  meal[cat]})
                    elif cat == "mealType":
                        dish.update({"mealType": meal[cat]})
            database.append(dish)
            print(database)
            return database
def get_filters_from_db(page):
    with get_db() as conn:
        db = conn.cursor()
        db.execute("SELECT * FROM filters")
        temp = db.fetchall()
        filters = []
        i = 0
        for attri in temp:
            filters.append({"name" : attri["name"],
                               "type" : attri["type"],
                               "quantity": attri["quantity"]})
            if page == "homepage":
                filters[i].update({"text": attri["homepage_text"]})
            elif page == "add meal":
                filters[i].update({"question"  : attri["add_meal_page_question"]})
            elif page == "add mealtype":
                filters[i].update({"question"  : attri["add_mealtype_page_question"]})
            elif page == "generate mealplan":
                filters[i].update({"question"  : attri["generate_mealplan_page_question"]})
            elif page == "design meal plan" :
                filters[i].update({"question"  : attri["generate_mealplan_page_question"],
                                   "scope"     : attri["scope"]})
            i += 1
    return filters
@app.route("/getMealAttributesFromDB", methods = ["Post"])
def getMealAttributesFromDB():
    print("/getMealAttributesFromDB")
    data = request.get_json()
    type = data["type"]
    output = []
    attributes = []
    with get_db() as conn:
        db = conn.cursor()
        db.execute("SELECT name FROM filters")
        filter = db.fetchall()
        for f in filter:
            db.execute(f"SELECT {f[0]} FROM mealTypes WHERE NAME  = ? AND user_id = ?", (type, session["user_id"]))
            attribute = db.fetchall()
            attribute  = attribute[0][0]
            if attribute == "enabled" or isinstance(attribute, int):
                print(attribute)
                attributes.append(f[0])
        for attri in attributes:
            db.execute("SELECT type, add_meal_page_question FROM filters WHERE name  = ?", (attri, ))
            subattributes = db.fetchall()
            for subattri in subattributes:
                output.append({"name": attri,
                                "type" : subattri[0],
                                "question": subattri[1]})
    print(output)
    return jsonify({"attributes" : output})
@app.route("/updatingDatabase", methods=["POST", "GET"])
@login_required
def updateDatabase():
    meal_plan = session["meal_plan"]
    with get_db() as conn:
        db = conn.cursor()
        for plan in meal_plan:
            for dish in plan["dishes"]:
                db.execute("UPDATE meals SET availability  = 0 WHERE name = ? AND mealType = ? AND user_id = ?",
                               (dish, plan["type"], session["user_id"]))
        conn.commit()
    return redirect(url_for("homepage"))
def selectMealPlanFromDB():
    meal_plans = []
    with get_db() as conn:
        db = conn.cursor()
        db.execute("SELECT name FROM mealPlans WHERE user_id  = ?", (session["user_id"], ))
        plans = db.fetchall()
        for plan in plans:
            meal_plans.append(plan["name"])
        meal_plans.append("new")
    return meal_plans
###################################################################
#HELPER methods
def splitFilters(filters):
    spF = {"binary" : {}, "quantity" : {}}
    with get_db() as conn:
        db = conn.cursor()
        for filter in filters:
            db.execute("SELECT type FROM filters WHERE name = ?", (filter, ))
            type = db.fetchall()
            type = type[0]["type"]
            spF[type].update({filter: filters[filter]})
    return spF
def filtersMet(dishPlan, filters, type):
    if type == "binary":
        for filter in filters:
            num  = 0
            for dish in dishPlan:
                if int(dish[filter]) == 1:
                    num += 1
            if num < int(filters.get(filter)):
                return filter
        return ""
    for filter in filters:
        num  = 0
        for dish in dishPlan:
            num += dish[filter]
        if num < int(filters.get(filter)):
            return filter
    return ""
def addItem(values, table):
    with get_db() as conn:
        db = conn.cursor()
        print("name: " + values.get("name"))
        db.execute(f"INSERT INTO {table} ('name','user_id') VALUES(?, ?)",
            (values.get("name"),
             session["user_id"]))
        conn.commit()
        for key in values:
            print(key + ": " + values.get(key))
            db.execute(f"UPDATE {table} SET {key} = ? WHERE name = ? AND user_id = ?",
                       (values.get(key),
                        values.get("name"),
                        session["user_id"]))
        if table == "meals":
            db.execute(f"UPDATE {table} SET availability = ? WHERE name = ? AND user_id = ?",
                       (session["cycle_length"],
                        values.get("name"),
                        session["user_id"]))
        conn.commit()
def getMealTypes():
    with get_db() as conn:
        db = conn.cursor()
        db.execute("SELECT name FROM mealTypes WHERE user_id = ?", (session["user_id"],))
        types  = db.fetchall()
        temp = []
        for type in types:
            temp.append(type["name"])
        return temp
def generateMealPlan(schedule):
    print("schedule ", schedule)
    mealPlan = []
    with get_db() as conn:
        db = conn.cursor()
        for meal in schedule:
            count = int(meal["num"])
            plan = {"day": meal["day"],
                    "time": meal["time"],
                    "type": meal["type"]}
            dishPlan = []
            filters = {}
            for key in meal.keys():
                if "_filter" in key:
                    name, excess = key.split("_")
                    filters.update({name : meal[key]})
            splF = splitFilters(filters)
            bF = splF["binary"]
            qF = splF["quantity"]
            while len(dishPlan) < count:
                f = filtersMet(dishPlan, bF, "binary")
                while len(f) != 0:
                    repeat  = True
                    while repeat:
                        repeat = False
                        db.execute(f"SELECT * FROM meals WHERE mealType = ? AND {f} = 1 LIMIT 1", (meal["type"], ))
                        temp = db.fetchone()
                        for d in dishPlan:
                            if temp["name"] in d.values():
                                repeat = True
                    dish = {"name": temp["name"]}
                    for t in temp.keys():
                        if t in bF.keys() or t in qF.keys():
                            dish.update({t: temp[t]})
                    dishPlan.append(dish)
                    f = filtersMet(dishPlan, bF, "binary")
                print(dishPlan)
                if len(dishPlan) < count:
                    db.execute("SELECT * FROM meals WHERE Mealtype  = ? LIMIT ?", (meal["type"], (count - len(dishPlan))))
                    dishes = db.fetchall()
                    for dish in dishes:
                        temp = {"name": dish["name"]}
                        for d in dish.keys():
                            if d in bF.keys() or d in qF.keys():
                                temp.update({d : dish[d]})
                        dishPlan.append(temp)
                for filter in qF:
                    c = 0
                    for dish in dishPlan:
                        db.execute(f"SELECT {filter} FROM meals WHERE name  = ?", (dish["name"], ))
                        val = db.fetchone()
                        c += int(val[filter])
                    if c < qF[filter]:
                        dishPlan.pop(random.randint(0, len(dishPlan)))
                        break
            plan.update({"dishes": dishPlan})
            mealPlan.append(plan)
    session["meal_plan"] = mealPlan
    print("mealPlan: ",  mealPlan)
    return render_template("displayMealPlan.html",
                            DB  = get_meals_from_db("generateMealPlan"),
                            mealPlan  = mealPlan,
                            login = True)
@app.route("/getSchedule", methods  = ["POST", "GET"])
@login_required
def getSchedule():
    if request.method == "GET":
        return render_template("getSchedule.html",
                               DAYS = DAYS,
                               login = True,
                               mealType = getMealTypes(),
                               alert_mssg = "",
                               TIME = TIME,
                               filters  = get_filters_from_db("design meal plan"))
    mealPlan = []
    plan = {}
    print(request.form)
    for meal in request.form:
        if "num" in meal:
            day, time, type, name = meal.split("_", 3)
            if "num" in plan.keys():
                mealPlan.append(plan)
                plan = {}
            plan.update({"day": day,
                         "time": time,
                         "type": type,
                         "num" : request.form[meal]})
        elif "filter" in meal:
            day, time, type, name = meal.split("_", 3)
            plan.update({name: request.form[meal]})
    mealPlan.append(plan)
    return generateMealPlan(mealPlan)
@app.route("/rerollMeal", methods=["Post"])
@login_required
def rerollMeal():
    with get_db() as conn:
        print("changing meal")
        db = conn.cursor()
        data = request.get_json()
        db.execute("SELECT * FROM meals WHERE name  = ? AND mealType = ?", (data["old_meal"], data["type"]))
        old_meal = db.fetchone()
        db.execute("SELECT * FROM filters")
        temp = db.fetchall()
        filters = []
        for f in temp:
            if f in old_meal.keys():
                filters.append({f : old_meal[f]})
        new_meal = "error"
        spFilters  = splitFilters(filters)
        for m in session["meal_plan"]:
            if (data["type"] == m["type"] and  m["day"] == data["day"] and m["time"] == data["time"]):
                    spFilters  = splitFilters(filters)
                    while True:
                            for dish in m["dishes"]:
                                if dish["name"] == data["old_meal"]:
                                    m["dishes"].remove(dish)
                            db.execute("SELECT name FROM meals WHERE mealType = ? AND availability >= ? AND user_id  = ? ORDER BY RANDOM() LIMIT 1",
                                        (data["type"], session["cycle_length"], session["user_id"]))
                            new_meal = db.fetchall()
                            new_meal = new_meal[0]['name']
                            m["dishes"].append(new_meal)
                            if len((filtersMet(m["dishes"], spFilters["binary"], "binary"))) == 0 and len((filtersMet(m["dishes"], spFilters["binary"], "quantity"))) == 0:
                                break
            print(new_meal)
            return jsonify({"meal": new_meal})
@app.route("/changeMealPlan", methods=["Post"])
@login_required
def changeMealPlan():
    print("Changing Meal Plan")
    data = request.get_json()
    for m in session["meal_plan"]:
        if m["day"] == data["day"] and m["time"] == data["time"] and m["type"] == data["type"]:
                for dish in m["dishes"]:
                    if dish["name"] == data["old_meal"]:
                        dish["name"] = data["new_meal"]
    return ""
#############################################################
#WEBSITE METHODS
@app.route("/", methods=["POST", "GET"])
@login_required
def homepage():
    with get_db() as conn:
        db  = conn.cursor()
        db.execute("SELECT cycle_length FROM users WHERE id  = ?", (session["user_id"],))
        limit = db.fetchall()
        limit  = limit[0]["cycle_length"]
    return render_template("homepage.html",
                           DB=get_meals_from_db("homepage"),
                           login=True,
                           cycle_limit  = limit,
                           mssg = request.args.get("mssg"))
@app.route("/designMealPlan", methods  = ["POST", "GET"])
@login_required
def designMealPlan():
    if request.method == "GET":
        return render_template("designMealPlan.html",
                               DAYS = DAYS,
                               login = True,
                               mealType = getMealTypes(),
                               alert_mssg = "",
                               TIME = TIME,
                               filters  = get_filters_from_db("design meal plan"))
    plan_name  = request.form.get("name")
    print(request.form)
    mealPlan = []
    for key in request.form:
        if "num_meal" in key:
            print(key)
            day, time, mealType, excess = key.split("_", 3)
            mealPlan.append({"day"  : day,
                             "time" : time,
                             "type" : mealType,
                             "num"  : request.form.get(key)})
        elif "filter" in key:
            day, time, type, name, excess = key.split("_", 4)
            for meal in mealPlan:
                if meal["day"] == day and meal["time"] == time and meal["type"] == type:
                    print("adding filter")
                    meal.update({name +"_filter" : request.form.get(key)})
    print(mealPlan)
    with get_db() as conn:
        db = conn.cursor()
        db.execute("UPDATE mealPlans SET name = ?, meals = ? WHERE user_id = ?", (plan_name,
                                                                                json.dumps(mealPlan),
                                                                                session["user_id"]))
        return redirect(url_for("homepage"))
@app.route("/addMeal", methods=["Post", "GET"])
@login_required
def addMeal():
    if request.method == "GET":
        return render_template("addMeal.html", types=getMealTypes(), login=True)
    addItem(request.form, "meals")
    return redirect(url_for("homepage", mssg = "Meal added to database"))
@app.route("/addMealType", methods=["Post", "GET"])
@login_required
def addMealType():
    if request.method == "GET":
        return render_template("addMealType.html", login = True, attributes = get_filters_from_db("add mealtype"))
    attributes = {"name" : request.form.get("name")}
    for attri in request.form.getlist("attributes"):
        attributes.update({attri : "enabled"})
    addItem(attributes, "mealTypes")
    return redirect(url_for("homepage", mssg = "Meal type added to database"))
@app.route("/removeMeal", methods=["POST", "GET"])
@login_required
def removeMeal():
    if request.method == "GET":
        meals = get_meals_from_db()
        return render_template("removeMeal.html", DB=meals, types=getMealTypes(), login=True)
    name = request.form.get("meal")
    type = request.form.get("type")
    with get_db() as conn:
        db = conn.cursor()
        db.execute("DELETE FROM meals WHERE name = ? AND mealType = ?", (name, type))
        conn.commit()
    return redirect(url_for("homepage", mssg = "Meal removed from database"))
#change
@app.route("/editMeal", methods=["Post", "GET"])
@login_required
def editMeal():
    if request.method == "GET":
        meals = get_meals_from_db()
        return render_template("editMeal.html", DB=meals, types=getMealTypes(), login=True)
    print(request.form.get("name"))
    with get_db() as conn:
        db = conn.cursor()
        db.execute("UPDATE meals SET mealType = ?,isExpensive = ?, isSimple = ? WHERE name = ? AND user_id = ?", (
            request.form.get("type"),
            request.form.get("isExpensive"),
            request.form.get("isSimple"),
            request.form.get("meal"),
            session["user_id"]))
        conn.commit()
    return redirect(url_for("homepage", mssg = "Database updated with the meal's new changes"))
@app.route("/settings", methods=["POST", "GET"])
@login_required
def settings():
    if request.method == "GET":
        with get_db() as conn:
            db = conn.cursor()
            db.execute("SELECT cycle_length, budget_limit FROM users WHERE id  = ?", (session["user_id"], ))
            result = db.fetchall()
        return render_template("settings.html", login=True, cycle_length = result[0]["cycle_length"], budget_limit = result[0]["budget_limit"])
    cycle_length = request.form.get("cycle_length")
    budget_limit = request.form.get("budget_limit")
    with get_db() as conn:
        db = conn.cursor()
        if cycle_length is not None:
            db.execute("SELECT cycle_length FROM users WHERE id = ?", (session["user_id"], ))
            og_cycle_length = db.fetchone()
            print(og_cycle_length["cycle_length"])
            diff = int(cycle_length) - int(og_cycle_length["cycle_length"])
            db.execute("UPDATE users SET cycle_length = ? WHERE id  = ?",
                       (cycle_length, session["user_id"]))
            db.execute("UPDATE meals set AVAILABILITY = AVAILABILITY + ? WHERE user_id = ?", (diff, session["user_id"]))
            session["cycle_length"] = cycle_length
        if budget_limit is not None:
            db.execute("UPDATE users SET budget_limit = ? WHERE id  = ?",
                       (budget_limit, session["user_id"]))
    return redirect(url_for("homepage", mssg = "Settings Updated"))
@app.route("/selectMealPlan", methods  = ["POST", "GET"])
@login_required
def selectMealPlan():
    if request.method == "GET":
        return render_template("selectMealPlan.html",
                               plans = selectMealPlanFromDB())
    if request.form.get("plan") == "new":
       return redirect(url_for("getSchedule"))
    with get_db() as conn:
        db = conn.cursor()
        db.execute("SELECT meals FROM mealPlans WHERE name = ? AND user_id = ? ", (request.form.get("plan"), session["user_id"]))
        meals = db.fetchall()
        meals = json.loads(meals[0]["meals"])
        print("meals", meals)
        generateMealPlan(meals)
    return redirect(url_for("homepage"))
############################################################################################
if __name__ == "__main__":
    app.run()
