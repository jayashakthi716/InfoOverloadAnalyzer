from flask import Flask,render_template,request,redirect,session
import sqlite3
import csv
from flask import make_response

app = Flask(__name__)
app.secret_key = "infooverload"

# ---------------- HOME ----------------

@app.route("/")
def home():
    return redirect("/login")


# ---------------- REGISTER ----------------

@app.route("/register",methods=["GET","POST"])
def register():

    if request.method=="POST":

        username=request.form["username"]
        email=request.form["email"]
        password=request.form["password"]

        conn=sqlite3.connect("database.db")
        cur=conn.cursor()

        cur.execute("""
        INSERT INTO users(username,email,password)
        VALUES(?,?,?)
        """,(username,email,password))

        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")


# ---------------- LOGIN ----------------

@app.route("/login",methods=["GET","POST"])
def login():

    if request.method=="POST":

        email=request.form["email"]
        password=request.form["password"]

        conn=sqlite3.connect("database.db")
        cur=conn.cursor()

        cur.execute("""
        SELECT * FROM users
        WHERE email=? AND password=?
        """,(email,password))

        user=cur.fetchone()

        if user:
            session["user_id"]=user[0]
            session["username"]=user[1]

            return redirect("/dashboard")

    return render_template("login.html")


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
    SELECT category,SUM(duration)
    FROM activities
    GROUP BY category
    """)

    rows = cur.fetchall()

    learning = 0
    entertainment = 0
    social = 0
    news = 0

    for row in rows:

        category = row[0]
        total = row[1]

        if category == "Learning":
            learning = total

        elif category == "Entertainment":
            entertainment = total

        elif category == "Social Media":
            social = total

        elif category == "News & Reading":
            news = total

    total_time = (
        learning +
        entertainment +
        social +
        news
    )

    score = (
        learning * 1.5 +
        news * 1.2 -
        entertainment * 0.5 -
        social * 0.3
    )

    score = max(
        0,
        min(
            100,
            int(score/10)
        )
    )

    cur.execute("""
    SELECT title,category,duration
    FROM activities
    ORDER BY id DESC
    LIMIT 5
    """)

    recent = cur.fetchall()

    # Get latest goal

    cur.execute("""
    SELECT learning_goal
    FROM goals
    WHERE user_id=?
    ORDER BY id DESC
    LIMIT 1
    """,(session["user_id"],))

    goal_row = cur.fetchone()

    goal = 0

    if goal_row:
        goal = goal_row[0]

    progress = 0

    if goal > 0:
        progress = int((learning/goal)*100)

        if progress > 100:
            progress = 100
    
    badges = []

    if learning >= 300:
        badges.append(
        "Learning Champion"
        )

    if score >= 80:
        badges.append(
        "Productivity Master"
        )

    if social <= 30:
        badges.append(
        "Focus Expert"
        )

    cur.execute("""
    SELECT DISTINCT activity_date
    FROM activities
    WHERE category='Learning'
    ORDER BY activity_date DESC
    """)

    learning_days = cur.fetchall()

    streak = len(learning_days)   
    return render_template(
        "dashboard.html",
        learning=learning,
        entertainment=entertainment,
        social=social,
        news=news,
        total_time=total_time,
        score=score,
        recent=recent,
        goal=goal,
        progress=progress,
        badges=badges,
        streak=streak
    )

# ---------------- ADD ACTIVITY ----------------

@app.route("/add",methods=["GET","POST"])
def add():

    if request.method=="POST":

        title=request.form["title"]
        category=request.form["category"]
        duration=request.form["duration"]
        date=request.form["date"]
        platform=request.form["platform"]

        conn=sqlite3.connect("database.db")
        cur=conn.cursor()

        cur.execute("""
        INSERT INTO activities
        (
        user_id,
        title,
        category,
        duration,
        activity_date,
        platform
        )
        VALUES(?,?,?,?,?,?)
        """,
        (
        session["user_id"],
        title,
        category,
        duration,
        date,
        platform
        ))

        conn.commit()
        conn.close()

        return redirect("/activities")

    return render_template("add_activity.html")


# ---------------- ACTIVITIES ----------------

@app.route("/activities")
def activities():

    search = request.args.get("search","")

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
    SELECT *
    FROM activities
    WHERE title LIKE ?
       OR category LIKE ?
    ORDER BY id DESC
    """,
    (
        f"%{search}%",
        f"%{search}%"
    ))

    data = cur.fetchall()

    return render_template(
        "activities.html",
        activities=data,
        search=search
    )


# ---------------- DELETE ----------------

@app.route("/delete/<int:id>")
def delete(id):

    conn=sqlite3.connect("database.db")
    cur=conn.cursor()

    cur.execute("""
    DELETE FROM activities
    WHERE id=?
    """,(id,))

    conn.commit()
    conn.close()

    return redirect("/activities")


# ---------------- ANALYTICS ----------------

@app.route("/analytics")
def analytics():

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    # Category totals
    cur.execute("""
    SELECT category,SUM(duration)
    FROM activities
    GROUP BY category
    """)

    rows = cur.fetchall()

    learning = 0
    entertainment = 0
    social = 0
    news = 0

    for row in rows:

        if row[0] == "Learning":
            learning = row[1]

        elif row[0] == "Entertainment":
            entertainment = row[1]

        elif row[0] == "Social Media":
            social = row[1]

        elif row[0] == "News & Reading":
            news = row[1]

    total_time = (
        learning +
        entertainment +
        social +
        news
    )

    score = (
        learning * 1.5 +
        news * 1.2 -
        entertainment * 0.5 -
        social * 0.3
    )

    score = max(
        0,
        min(100,int(score/10))
    )

    cur.execute("""
    SELECT activity_date,
    SUM(duration)
    FROM activities
    GROUP BY activity_date
    ORDER BY activity_date
    LIMIT 7
    """)

    weekly_data = cur.fetchall()

    dates = []
    minutes = []

    for row in weekly_data:

        dates.append(row[0])
        minutes.append(row[1])

    cur.execute("""
    SELECT substr(activity_date,1,7),
    SUM(duration)
    FROM activities
    GROUP BY substr(activity_date,1,7)
    """)

    monthly_data = cur.fetchall()

    months=[]
    month_minutes=[]

    for row in monthly_data:

        months.append(row[0])
        month_minutes.append(row[1])

    return render_template(
        "analytics.html",
        learning=learning,
        entertainment=entertainment,
        social=social,
        news=news,
        total_time=total_time,
        score=score,
        dates=dates,
        minutes=minutes,
        months=months,
        month_minutes=month_minutes
    )


# ---------------- GOALS ----------------

@app.route("/goals")
def goals():
    return render_template("goals.html")


# ---------------- SUGGESTIONS ----------------

@app.route("/suggestions")
def suggestions():

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
    SELECT category,SUM(duration)
    FROM activities
    GROUP BY category
    """)

    rows = cur.fetchall()

    learning = 0
    entertainment = 0
    social = 0
    news = 0

    for row in rows:

        category = row[0]
        duration = row[1]

        if category == "Learning":
            learning = duration

        elif category == "Entertainment":
            entertainment = duration

        elif category == "Social Media":
            social = duration

        elif category == "News & Reading":
            news = duration

    suggestions = []

    suggestions.append({
    
    "title" : "Increase Learning",
    "message ": "Try adding at least 30 more minutes of learning each day."
    }
    )

    if entertainment > learning:
        suggestions.append(
            "You spend more time on entertainment than learning. Consider reducing entertainment by 30-60 minutes daily."
        )

    if social > 120:
        suggestions.append(
            "Your social media usage is high. Try setting a daily limit."
        )

    if learning < 60:
        suggestions.append(
            "Learning time is low. Aim for at least 60 minutes per day."
        )

    if news > 90:
        suggestions.append(
            "Too much news consumption can lead to information overload."
        )

    if len(suggestions) == 0:
        suggestions.append(
            "Excellent! Your digital habits look balanced."
        )

    return render_template(
        "suggestions.html",
        suggestions=suggestions
    )


# ---------------- PROFILE ----------------

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
    SELECT COUNT(*)
    FROM activities
    WHERE user_id=?
    """,(session["user_id"],))

    activity_count = cur.fetchone()[0]

    cur.execute("""
    SELECT SUM(duration)
    FROM activities
    WHERE user_id=?
    """,(session["user_id"],))

    total = cur.fetchone()[0]

    if total is None:
        total = 0

    score = min(100, int(total/10))

    streak = activity_count

    return render_template(
        "profile.html",
        total_time=total,
        activity_count=activity_count,
        score=score,
        streak=streak
    )

# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# ---------------- EXPORT ----------------
@app.route("/export")
def export():

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
    SELECT *
    FROM activities
    """)

    data = cur.fetchall()

    response = make_response()

    response.headers[
    "Content-Disposition"
    ] = "attachment; filename=activities.csv"

    response.headers[
    "Content-Type"
    ] = "text/csv"

    writer = csv.writer(response.stream)

    writer.writerow([
        "ID",
        "Title",
        "Category",
        "Duration",
        "Date"
    ])

    for row in data:
        writer.writerow(row)

    return response

# ---------------- GOAL ROUTE ----------------

@app.route("/save_goal", methods=["POST"])
def save_goal():

    target = request.form["target"]

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO goals(user_id,learning_goal)
    VALUES(?,?)
    """,
    (
        session["user_id"],
        target
    ))

    conn.commit()
    conn.close()

    return redirect("/goals")

@app.route("/edit/<int:id>",methods=["GET","POST"])
def edit(id):

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    if request.method=="POST":

        title=request.form["title"]
        category=request.form["category"]
        duration=request.form["duration"]

        cur.execute("""
        UPDATE activities
        SET title=?,
            category=?,
            duration=?
        WHERE id=?
        """,
        (
        title,
        category,
        duration,
        id
        ))

        conn.commit()

        return redirect("/activities")

    cur.execute("""
    SELECT *
    FROM activities
    WHERE id=?
    """,(id,))

    activity=cur.fetchone()

    return render_template(
        "edit_activity.html",
        activity=activity
    )

if __name__=="__main__":
    app.run(debug=True)