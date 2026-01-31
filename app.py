from flask import Flask, render_template, request, session, jsonify
import sqlite3
app  = Flask(__name__)
app.secret_key = "your-very-secret-key-here"

dinner_set = ["MEAT", "VEGETABLE", "STAPLE"]
meal_types = ["LUNCH", "MEAT", "VEGETABLE", "STAPLE"]
mainMenuOptions = ["CREATE MENU PLAN", "ADD MEAL", "REMOVE MEAL", "EDIT MEAL"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
cycleLength = 3


def get_db():
    conn = sqlite3.connect("meals.db", timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn
def get_meals_from_db():
        with get_db() as conn:
            db = conn.cursor()
            db.execute("SELECT * FROM mealsTable")
            meals = db.fetchall()
            return meals
@app.route("/", methods = ["Post", "Get"])
def mainMenu():
    meals = get_meals_from_db()
    return render_template("mainMenu.html", options = mainMenuOptions, DB = mealss)
@app.route("/menu", methods = ["Post"])
def handle_menu():
    choice  = request.form.get("option")
    match (choice):
        case ("CREATE MENU PLAN"):
            return render_template("getSchedule.html", DAYS = DAYS)
        case ("ADD MEAL"):
            return render_template("getNewMeal.html", types = meal_types)
        case ("REMOVE MEAL"):
            meals = get_meals_from_db()
            return render_template("removeMeal.html", DB  = meals, types = meal_types)
        case("EDIT MEAL"):
            meals = get_meals_from_db()
            return render_template("editMeal.html", DB  = meals, types = meal_types)
    meals = get_meals_from_db()
    return render_template("mainMenu.html", options = mainMenuOptions, DB  = meals)
@app.route("/generate", methods = ["Post"])
def generateMealPlan():
    with get_db() as conn:
        db = conn.cursor()
        db.execute("UPDATE mealsTable SET availability = availability + 1 WHERE availability != 3")
        conn.commit()
        meal_plan = []
        for key in request.form:
            day, meal = key.split("_", 1)
            meal_plan.append({
                "day": day,
                "type": meal,
                "meal": request.form[key],
            })
        for i in range(len(meal_plan)):
            if (meal_plan[i].get("meal") == "Dinner"):
                dish_plan = []
                if ((i+1) < len(meal_plan) and meal_plan[i+1].get("meal") == "simple"):
                    for dish in dinner_set:
                        db.execute("SELECT name FROM mealsTable WHERE mealType =  ? AND availability = ? AND IsSIMPLE = ? ORDER BY RANDOM() LIMIT 1", (dish.upper(), cycleLength, 1))
                        dinner = db.fetchall()
                        dish_plan.append(dinner[0]["name"])
                else:
                    for dish in dinner_set:
                        db.execute("SELECT name FROM mealsTable WHERE mealType =  ? AND availability = ? ORDER BY RANDOM() LIMIT 1",(dish.upper(), cycleLength))
                        dinner = db.fetchall()
                        dish_plan.append(dinner[0]["name"])
            elif (meal_plan[i].get("meal") == "Lunch"):
                dish_plan = ""
                db.execute("SELECT name FROM mealsTable WHERE mealType =  ? AND availability = ? ORDER BY RANDOM() LIMIT 1", ("LUNCH", cycleLength, ))
                lunch = db.fetchall()
                dish_plan = lunch[0]["name"]
            meal_plan[i]["meal"] = dish_plan
    meal_plan = [meal for meal in meal_plan if meal["type"] != "simple"]
    session["meal_plan"] = convertDinnerToType(meal_plan)
    meals = get_meals_from_db()
    return render_template("mealPlan.html",meal_plan =  session["meal_plan"], DB  = meals)


@app.route("/rerollMeal", methods = ["Post"])
def changeMeal():
    with get_db() as conn:
        print("changing meal")
        db  = conn.cursor()
        data  = request.get_json()
        day = data["day"]
        meal_type = data["type"]
        db.execute("SELECT name FROM mealsTable WHERE mealType =  ? AND availability = ? ORDER BY RANDOM() LIMIT 1", (meal_type.upper(), cycleLength))
        new_meal = db.fetchall()
    new_meal = new_meal[0]['name']
    for m in session["meal_plan"]:
        if (meal_type  == "lunch"):
            if m["day"] == day and m["type"] == meal_type:
                m["meal"] = new_meal
                break
        else:
            if m["day"] == day and m["type"] == "dinner":
                m["meal_by_type"][meal_type] = new_meal
    return jsonify({"meal": new_meal})

@app.route("/updatingDatabase", methods = ["Post"])
def updateDatabase():
    meal_plan = session["meal_plan"]
    with get_db() as conn:
        db  = conn.cursor()
        for plan in meal_plan:
            if plan['type'] == 'dinner':
                for type in dinner_set:
                    db.execute("UPDATE mealsTABLE SET availability  = 0 WHERE name = ?", (plan["meal_by_type"][type], ))
            else:
                name = plan['meal']
                db.execute("UPDATE mealsTABLE SET availability  = 0 WHERE name = ?", (name, ))
        conn.commit()
    meals = get_meals_from_db()
    return render_template("mainMenu.html", options = mainMenuOptions, DB = meals)

@app.route("/addMeal", methods = ["Post"])
def addMeal():
     name  = request.form.get("name")
     type = request.form.get("type")
     isExpensive = request.form.get("isExpensive")
     isSimple = request.form.get("isSimple")
     with get_db() as conn:
         db = conn.cursor()
         db.execute("INSERT INTO mealsTable ('name', 'mealType', 'isExpensive', 'isSimple', 'availability') VALUES(?, ?, ?, ?, 3)", (name, type, isExpensive, isSimple))
         conn.commit()
     meals = get_meals_from_db()
     return render_template("mainMenu.html", options = mainMenuOptions, DB  = meals)

@app.route("/changeMealPlan", methods = ["Post"])
def changeMealPlan():
    print("Changing Meal Plan")
    data = request.get_json()
    for m in session["meal_plan"]:
         if data["type"] == "lunch":
            if m["day"] == data["day"] and m["type"] == data["type"]:
                m["meal"] = data["new_meal"]
         else:
            if m["day"] == data["day"] and m["type"] == "dinner":
                m["meal_by_type"][data["type"]] = data["new_meal"]
                print(m["meal_by_type"][data["type"]])
    return ""

def convertDinnerToType(meal_plan):
    for plan in meal_plan:
        if plan['type'] == 'dinner' and isinstance(plan['meal'], list):
            plan['meal_by_type'] = {
                'MEAT': plan['meal'][0],
                'VEGETABLE': plan['meal'][1],
                'STAPLE': plan['meal'][2]
            }
    return meal_plan
@app.route ("/removeMeal", methods = ["Post"])
def removeMeal():
    name  = request.form.get("meal")
    type = request.form.get("type")
    with get_db() as conn:
        db = conn.cursor()
        db.execute("DELETE FROM mealsTable WHERE name = ? AND mealType = ?", (name, type))
        conn.commit()
    meals = get_meals_from_db()
    return render_template("mainMenu.html", options = mainMenuOptions, DB  = meals)
@app.route("/editMeal", methods  = ["Post"])
def editMeal():
    print(request.form.get("name"))
    with get_db() as conn:
        db  = conn.cursor()
        db.execute("UPDATE mealsTable SET mealType = ?,isExpensive = ?, isSimple = ? WHERE name = ?",(
                    request.form.get("type"),
                    request.form.get("isExpensive"),
                    request.form.get("isSimple"),
                    request.form.get("meal")))
        conn.commit()
    meals = get_meals_from_db()
    return render_template("mainMenu.html", options = mainMenuOptions, DB  = meals)
if __name__ == "__main__":
    app.run()
