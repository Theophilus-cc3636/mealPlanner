








@app.route("/selectMealPlan", methods = ["Post", "GET"])
@login_required
def selectMealPlan():
    if request.method == "GET":
        return render_template(selectMealPlan(), )
    if request.form.get("schedule") == "new":
        return generateMealPlan()
    else:
        return selectMealPlanFromDB()

@app.route("/generate", methods=["Post", "GET"])
@login_required
# structure of meal plan was influenced by chatgpt
def generateMealPlan():
    if request.method == "GET":
        return render_template("getSchedule.html",
                               DAYS=DAYS,
                               login=True,
                               TIME  = TIME,
                               filters = get_filters_from_db("generate mealplan"),
                               alert_mssg = "")
    with get_db() as conn:
        db = conn.cursor()
        db.execute("UPDATE meals SET availability = availability + 1 WHERE availability < ?",
                   (session["cycle_length"], ))
        db.execute("SELECT budget_limit FROM users WHERE id  = ?", (session["user_id"], ))
        exp_limit = db.fetchall()
        exp_limit = exp_limit[0]["budget_limit"]
        conn.commit()

    meal_plan = []
    for key in request.form:
        day, meal = key.split("_", 1)
        meal_plan.append({
            "day": day,
            "type": meal,
            "meal": request.form[key],
        })
    mssg = minimum_meals_required(meal_plan)
    if mssg is not None:
        return render_template("getSchedule.html", DAYS = DAYS, login = True, alert_mssg = mssg)
    exp_counter = 0
    for i in range(len(meal_plan)):
        exp_limit_reached  = exp_counter >= exp_limit
        if (meal_plan[i].get("meal") == "Dinner"):
            dish_plan = []
            isSimple = False
            if ((i+1) < len(meal_plan) and meal_plan[i+1].get("meal") == "Simple"):
                isSimple = True
            for dish in dinner_set:
                meal = get_meal(dish, isSimple, exp_limit_reached, 0)
                if meal[0]["isExpensive"] == 1:
                    exp_counter += 1
                dish_plan.append(meal[0]["name"])
        elif meal_plan[i].get("type") == "num":
            num = (int)(meal_plan[i].get("meal"))-3
            if num != 0:
                diff = 1
                if meal_plan[i-1].get("meal") != "Dinner":
                    diff = 2
                dinner = get_meal("OTHER", False, exp_limit_reached, num)
                for meal in dinner:
                    meal_plan[i-diff]["meal"].append(meal["name"])
                    if meal["isExpensive"] == 1:
                        exp_counter += 1
            continue
        elif (meal_plan[i].get("meal") == "Lunch"):
            lunch = get_meal(meal_plan[i].get("meal").upper(), False, False, 0)
            dish_plan = lunch[0]["name"]
        else:
            continue
        meal_plan[i]["meal"] = dish_plan
    meal_plan = [meal for meal in meal_plan if meal["type"] != "simple" and meal["type"] != "num"]
    session["meal_plan"] = convertDinnerToType(meal_plan)
    return render_template("mealPlan.html", meal_plan=meal_plan, DB=get_meals_from_db(), login=True)
#change
def minimum_meals_required(meal_plan):
    lunch_counter  = 0
    dinner_counter = 0
    other_counter  = 0
    simple_counter = 0
    for i in range(len(meal_plan)):
        if (meal_plan[i].get("meal") == "Dinner"):
            dinner_counter += 1
        elif meal_plan[i].get("type") == "simple":
            simple_counter +=1
        elif meal_plan[i].get("type") == "num":
            num = (int)(meal_plan[i].get("meal"))-3
            other_counter += num
            continue
        elif (meal_plan[i].get("meal") == "Lunch"):
            lunch_counter += 1
        else:
            continue
    with get_db() as conn:
        db = conn.cursor()
        for type in meal_types:
            db.execute("SELECT COUNT (*) FROM meals WHERE user_id  = ? AND mealType = ?", (session["user_id"], type ))
            max  = db.fetchone()
            max = max[0]
            if type  == "LUNCH":
                db.execute("SELECT COUNT (*) FROM meals WHERE user_id  = ? AND mealType = ?", (session["user_id"], type))
                max  = db.fetchone()
                max = max[0]
                if max < lunch_counter:
                    return "not enough " + type + " type meals in database to create chosen meal plan"
            else:
                db.execute("SELECT COUNT (*) FROM meals WHERE user_id  = ? AND isExpensive = 0 AND mealType = ?", (session["user_id"], type))
                maxNotE  = db.fetchone()
                maxNotE = maxNotE[0]
                db.execute("SELECT COUNT (*) FROM meals WHERE user_id  = ? AND isSimple= 1 AND mealType = ?", (session["user_id"], type))
                maxS  = db.fetchone()
                maxS = maxS[0]
                db.execute("SELECT COUNT (*) FROM meals WHERE user_id  = ? AND mealType = ?", (session["user_id"], type))
                max  = db.fetchone()
                max = max[0]
                if maxS < simple_counter:
                            return "not enough simple meals in database to create chosen meal plan"
                if type != "OTHER":
                    if maxNotE < dinner_counter or maxS < simple_counter or max < dinner_counter:
                        return "not enough " + type +" type meals in database to create chosen meal plan"
                else:
                    if maxNotE < other_counter or maxS < simple_counter or max < other_counter:
                        return "not enough " + type +" type meals in database to create chosen meal plan"
    return None

#change
def get_meal(type, isSimple, exp_limit_reached, num):
    with get_db() as conn:
        db = conn.cursor()
        hvMeal = False
        while (not hvMeal):
            if num == 0:
                if (not isSimple and not exp_limit_reached) or type == "LUNCH":
                    db.execute("SELECT name, isExpensive FROM meals WHERE mealType =  ? AND availability >= ? AND user_id  = ? ORDER BY RANDOM() LIMIT 1", (
                        type.upper(), session["cycle_length"], session["user_id"]))
                elif (isSimple and exp_limit_reached):
                    db.execute("SELECT name, isExpensive FROM meals WHERE mealType =  ? AND availability >= ? AND IsSIMPLE = 1 AND isExpensive = 0 AND user_id  = ? ORDER BY RANDOM() LIMIT 1", (
                        type.upper(), session["cycle_length"], session["user_id"]))
                elif (isSimple):
                    db.execute("SELECT name, isExpensive FROM meals WHERE mealType =  ? AND availability >= ? AND IsSIMPLE = 1 AND user_id  = ? ORDER BY RANDOM() LIMIT 1", (
                        type.upper(), session["cycle_length"], session["user_id"]))
                elif (exp_limit_reached):
                    db.execute("SELECT name, isExpensive FROM meals WHERE mealType =  ? AND availability >= ? AND IsExpensive = 0 AND user_id  = ? ORDER BY RANDOM() LIMIT 1", (
                        type.upper(), session["cycle_length"], session["user_id"]))
            else:
                db.execute("SELECT name, isExpensive FROM meals WHERE mealType =  ? AND availability >= ? AND user_id  = ? ORDER BY RANDOM() LIMIT ?",
                           (type.upper(), session["cycle_length"], session["user_id"], num))

            meal = db.fetchall()
            if len(meal) == 0:
                db.execute("UPDATE meals SET availability = availability + 1 WHERE availability < ? AND mealType = ? and user_id = ?",
                           (type.upper(), session["cycle_length"], session["user_id"]))
                conn.commit()
            else:
                hvMeal = True
        return meal
#change
# idea of using and understanding of json was given by chatgpt
@app.route("/changeMealPlan", methods=["Post"])
@login_required
def changeMealPlan():
    print("Changing Meal Plan")
    data = request.get_json()
    for m in session["meal_plan"]:
        if m["day"] == data["day"] and m["time"] = data["time" and m["type"] == data["type"]:
                m["dishes"].remove(data["old_meal"])
                m["dishes"].append(data["new_meal"])
    return ""

