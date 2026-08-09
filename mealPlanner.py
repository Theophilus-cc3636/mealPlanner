from cs50 import get_string
from cs50 import get_int
from cs50 import SQL
availableMenuInputs = ["CREATEMENUPLAN", "ADDMEAL", "REMOVEMEAL"]
availableMealTypes = ["LUNCH", "MEAT", "VEGETABLE", "STAPLE", "SOUP"]
availableBoolTypes = [0, 1]
cycleLength = 3
dayList = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
db  = SQL("sqlite:///meals.db")
def main():
    verified  = False
    while not(verified):
        input = printMenu().replace(" ", "").upper();
        print(input)
        verified  = verifyUserInput(input, availableMenuInputs)
    match input:
        case "CREATEMENUPLAN":
            generateMealPlan()
        case "ADDMEAL":
            addMeal()
        case "REMOVEMEAL":
            print("")
def printMenu():
    print("MENU\n" +
            "1. Create Menu Plan\n" +
            "2. Add Meal\n" +
            "3. Remove Meal\n")
    option  = get_string("Enter option:  ")
    return option
def verifyUserInput(option, availableInputs):
    print("Verifying User input...")
    for availableInput in availableInputs:
        if option == availableInput:
            return True
    print("Incorrect Input")
    return False
def addMeal():
    print("ADD MENU\n")
    name  = get_string("Enter name of new meal: ")
    while (True):
        mealType = get_string("Enter type of meal:  ").replace(" ", "").upper()
        if (verifyUserInput(mealType, availableMealTypes)):
            break
    while (True):
        isExpensive = convertToBool(get_string("Is the meal expensive(yes or no): "))
        if(verifyUserInput(isExpensive, availableBoolTypes)):
            break
    while (True):
        isSimple = convertToBool(get_string("Is the meal simple(yes or no): "))
        if(verifyUserInput(isExpensive, availableBoolTypes)):
            break
    db.execute("INSERT INTO mealsTABLE (name, mealType, isExpensive, isSimple, availability) VALUES (?, ?, ?, ?, ?)", name, mealType, isExpensive, isSimple, cycleLength)
def convertToBool(input):
    input = input.replace(" ", "").upper()
    if (input  == "YES"):
        return 1
    elif (input == "NO"):
        return 0
    else:
        return -1
def generateMeal(mealType, dayNum):
    list = db.execute("SELECT name FROM mealsTable WHERE mealType =  ? AND availability = ? ORDER BY RANDOM() LIMIT 1", mealType.upper(), cycleLength)
    print(list[0]["name"])
    for meal in list:
        while (True):
            mealName = meal["name"]
            print(mealName)
            while(True):
                input = convertToBool(get_string("Is the meal statisfactory (yes or no): "))
                if(verifyUserInput(input, availableBoolTypes)):
                    break
                if (input == 1):
                    db.execute("UPDATE mealsTable SET availability = 0 where name = ?", mealName)
                    entryName = "Day " + str(dayNum) + " " + mealType
                    return{entryName : lunchName}

def generateMealPlan():
    mealPlan = []
    numDays = get_int("How many days do you need to cook: ")
    for i in range(0, numDays):
        print("Day ", i)
        for mealType in availableMealTypes:
            while (True):
                input = convertToBool(get_string("Are you cooking " + mealType + " on this day: "))
                if (verifyUserInput(input, availableBoolTypes)):
                    break
            if input == 1:
                mealPlan.append(generateMeal(mealType, i))
            elif mealType == "MEAT":
                break

main()
