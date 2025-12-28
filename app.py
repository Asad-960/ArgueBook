from flask import Flask, session, request, render_template, redirect
from flask_session import Session
from functools import wraps
from helpers import get_image
from werkzeug.security import check_password_hash, generate_password_hash
from flask_socketio import SocketIO, join_room, leave_room
from cs50 import SQL
import datetime


app = Flask(__name__)
sio = SocketIO(app, manage_session=False)

db = SQL("sqlite:///argue.db")
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

""" Checks if a user is logged in"""


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_id') is None:
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated_function


""" Returns an error message """


def apology(a, f):
    return render_template("apology.html", error="Error : " + str(a)+"  " + f), a


""" Enter every user to a room where he can recieve messages when he's active"""


@sio.event
@login_required
def connect():
    user = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    db.execute("UPDATE friends SET status=? WHERE friendname=?", "online", user)
    join_room(session['user_id'])


""" Remove him from his room when he disconnects """


@sio.event
@login_required
def disconnect():
    user = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    db.execute("UPDATE friends SET status=? WHERE friendname =?", "offline", user)
    leave_room(session['user_id'])


""" Display all the post of user and his friend """


@app.route("/", methods=["POST", "GET"])
@login_required
def home():
    user = db.execute("SELECT name FROM users WHERE id =?", session['user_id'])[0]['name']
    posts = db.execute(
        "SELECT * FROM feed WHERE user = ? OR user IN (SELECT friendname FROM friends WHERE username = ?)", user, user)
    posts.reverse()
    return render_template("home.html", posts=posts)


""" Upon recieving a new post emit it to every online friend"""


@sio.event
@login_required
def newposts(message):
    time = datetime.date.today()
    user = db.execute("SELECT name, picture FROM users WHERE id =?", session['user_id'])
    post = [user[0]['name'], message, str(time), user[0]['picture']]
    sio.emit('newpost', post, to=session['user_id'])
    db.execute("INSERT INTO feed (user, post, like,time, picture) VALUES(?, ?, ?, ?, ?)",
               user[0]['name'], message, "0", time, user[0]['picture'])
    friends = db.execute(
        "SELECT friendname FROM friends WHERE username =? And status=?", user[0]['name'], "online")
    if friends:
        for names in friends:
            id = db.execute("SELECT id FROM users WHERE name=?", names['friendname'])[0]['id']
            sio.emit('newpost', post, room=id)


""" Return all the comment of the post that is clicked """


@app.route("/comments", methods=["POST"])
def comments():
    postno = request.form.get("comment")
    post = db.execute("SELECT * FROM feed WHERE postno=?", postno)
    comments = db.execute(
        "SELECT user, comment, time, picture FROM comments JOIN users ON users.name = comments.user WHERE postno=?", postno)
    db.execute("UPDATE users SET commenting=? WHERE id=?", postno, session['user_id'])
    return render_template("comments.html", comments=comments, post=post)


""" If new comment is recieved then emit it to all the users that are online and are in the same comment tab """


@sio.event
def newcomment(postdata):
    time = datetime.date.today()
    postuser = db.execute("SELECT user FROM feed WHERE postno=?", postdata['postno'])[0]['user']
    allrooms = db.execute(
        "SELECT id, commenting FROM users WHERE name IN (SELECT friendname FROM friends WHERE username=? AND status=?) OR name=?", postuser, "online", postuser)
    user = db.execute("SELECT name, picture FROM users WHERE id =?", session['user_id'])
    db.execute("INSERT INTO comments (postno, user, time, comment) VALUES (?, ?, ?, ?)",
               postdata['postno'], user[0]['name'], time, postdata['text'])
    for rooms in allrooms:
        if rooms['commenting'] == postdata['postno']:
            sio.emit('newcomment', {"user": user[0]['name'], "picture": user[0]['picture'], "time": str(
                time), "comment": postdata['text']}, room=rooms['id'])


""" If someone likes a post update the no. of likes for that post"""


@sio.event
def newlike(post):
    user = db.execute("SELECT name FROM users WHERE id =?", session['user_id'])[0]['name']
    try:
        like = db.execute("SELECT like FROM feed WHERE postno=?", post['postno'])[0]['like']
    except:
        return False
    """" Check if user has already liked  """
    if not db.execute("SELECT * FROM likes WHERE user=? AND postno=?", user, post['postno']):
        db.execute("UPDATE feed SET like=? WHERE postno=?", like + 1, post['postno'])
        db.execute("INSERT INTO likes (postno, user) VALUES (?, ?)", post['postno'], user)
        return True
    return False


""" Login user """


@app.route("/login", methods=["POST", "GET"])
def login():
    if request.method == "POST":
        session.clear()
        password = request.form.get('password')
        username = request.form.get('username')
        user = db.execute("SELECT * FROM users WHERE name=?", username)
        """ Check validity """
        if not username or not password:
            return apology(400, "Field cannot be empty")
        if len(user) != 1 or not check_password_hash(user[0]['hash'], password):
            return apology(400, "Incorrect username/password")
        session['user_id'] = user[0]['id']
        return redirect("/")
    return render_template("login.html")


""" Register User """


@app.route("/register", methods=["POST", "GET"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")
        if not username or not password or not confirmation:
            return apology(400, "Fields cannot be empty")
        if len(password) < 8:
            return apology(400, "Password not allowed")
        if password != confirmation:
            return apology(400, "Password do not match")
        if len(username) < 4 or len(username) > 8:
            return apology(400, "Username not allowed")
        if db.execute("SELECT * FROM users WHERE name=?", username):
            return apology(400, "Username already selected")
        """ Add a guest picture for new user """
        db.execute("INSERT INTO users(name, hash, picture) VALUES(?, ?, ?)", username, generate_password_hash(
            password), "https://res.cloudinary.com/dl1gndi8b/image/upload/c_pad,w_170/v1716776270/Guest.jpg")
        return redirect("/login")
    return render_template("register.html")


""" Return all users that can be added as friend """


@app.route('/people')
@login_required
def people():
    name = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    user = db.execute("SELECT name FROM users WHERE name NOT IN (SELECT friendname FROM friends WHERE username=?) AND name NOT IN (SELECT user FROM requests WHERE friend=? AND status=?) AND id != ?",
                      name, name, "pending", session['user_id'])
    return render_template("people.html", users=user)


""" Add friend requests to the request table and return true to client side """


@sio.event
@login_required
def addfriend(name):
    time = datetime.date.today()
    thisuser = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    requests = db.execute("SELECT * FROM requests WHERE user=? AND friend=?", thisuser, name)

    """ The one who sent request is added at the friend column of requests """
    if not requests:
        db.execute("INSERT INTO requests (user, friend, status, time) VALUES (?, ?, ?, ?)",
                   name, thisuser, "pending", time)
    else:
        db.execute("UPDATE requests SET status=? WHERE user=? AND friend=?",
                   "accepted", thisuser, name)
        db.execute("INSERT INTO friends(username, friendname) VALUES(?, ?)", thisuser, name)
        db.execute("INSERT INTO friends(username, friendname) VALUES(?, ?)", name, thisuser)

    return True


""" Show user picture, name and posts to user profile """


@app.route('/profile')
@login_required
def profile():
    user = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    feed = db.execute("SELECT * FROM feed WHERE user=?", user)
    feed.reverse()
    picture = db.execute("SELECT picture FROM users WHERE id=?", session['user_id'])[0]['picture']
    return render_template("profile.html", feed=feed, picture=picture, user=user)


""" Upon recieving image from server upload it to cloud and return url """


@sio.event
@login_required
def newpicture(img):
    name = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    new_url = get_image(img, name)

    db.execute("UPDATE users SET picture=? WHERE id=?", new_url, session['user_id'])
    db.execute("UPDATE feed SET picture=? WHERE user=?", new_url, name)
    return new_url


""" Show all the friends in the chats page """


@app.route('/chats')
@login_required
def chats():
    user = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    names = db.execute("SELECT friendname FROM friends WHERE username =?", user)
    return render_template("chats.html", names=names)


""" When a friend name is clicked then return all the chat history with him """


@sio.event
@login_required
def startChat(friend):
    user = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    alldata = db.execute(
        "SELECT user, friend, message, time, picture FROM chats JOIN users ON chats.user = users.name  WHERE (user=? AND friend=?) OR (user=? AND friend=?)", user, friend, friend, user)
    db.execute("UPDATE users SET texting=? WHERE name=?", friend, user)
    return alldata


""" If a private message is sent then upload it to database and emit it to both users if they are active"""


@sio.event
@login_required
def newMessage(message):
    print(message)
    time = datetime.date.today()
    user = db.execute("SELECT name, picture, texting FROM users WHERE id=?", session['user_id'])
    db.execute("INSERT INTO chats(user, friend, message, time) VALUES(?, ?, ?, ?)",
               user[0]['name'], message['friend'], message['message'], time)
    status = db.execute("SELECT status from friends WHERE username=? AND friendname=?",
                        user[0]['name'], message['friend'])[0]['status']

    friendtexting = db.execute("SELECT texting FROM users WHERE name=?",
                               message['friend'])[0]['texting']

    if status == "online" and user[0]['texting'] == message['friend'] and friendtexting == user[0]['name']:
        friend = db.execute("SELECT id FROM users WHERE name=?", message['friend'])
        sio.emit("new_message", {"name": message['friend'], "picture": user[0]['picture'],
                 "message": message['message'], "time": str(time), "sender": "false"}, to=friend[0]['id'])
    sio.emit("new_message", {"name": user[0]['name'], "picture": user[0]['picture'],
             "message": message['message'], "time": str(time), "sender": "true"}, to=session['user_id'])


""" Show All friend requests """


@app.route('/requests')
@login_required
def requests():
    name = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    request = db.execute(
        "SELECT friend, time  FROM  requests WHERE status=? AND user=?", "pending", name)
    return render_template("request.html", requests=request)


""" Add friend and set request status 'accept' """


@sio.event
@login_required
def accept(friendname):
    username = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    db.execute("INSERT INTO friends(username, friendname) VALUES(?, ?)", username, friendname)
    db.execute("INSERT INTO friends(username, friendname) VALUES(?, ?)", friendname, username)
    db.execute("UPDATE requests SET status=? WHERE user=? AND friend=?",
               "accepted", username, friendname)
    return True


""" In case of reject delete the request and send true to client side"""


@sio.event
@login_required
def decline(friendname):
    username = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]['name']
    db.execute("DELETE FROM requests WHERE user=? AND friend=?", username, friendname)
    return True


""" Return settings """


@app.route('/setting', methods=["POST", "GET"])
@login_required
def settings():
    if request.method == "POST":
        password = request.form.get('password')
        username = request.form.get('username')
        user = db.execute("SELECT name, hash FROM users WHERE id=?", session['user_id'])
        """ If username change request has been made validate and change username """
        if username or password:
            if not check_password_hash(user[0]['hash'], password):
                return apology(400, "Password do not match")
            if len(username) < 4 or len(username) > 8:
                return apology(400, "Username not allowed")
            if db.execute("SELECT * FROM users WHERE name=?", username):
                return apology(400, "Username already selected")
            db.execute("UPDATE users SET name=? WHERE id=?", username, session['user_id'])
            """ Else validate password and change it """
        else:
            oldpassword = request.form.get('oldpassword')
            newpassword = request.form.get('newpassword')
            confirmation = request.form.get('confirmation')
            if not oldpassword or not newpassword or not confirmation:
                return apology(404, "Fields can not be empty")
            if not check_password_hash(user[0]['hash'], oldpassword):
                return apology(400, "Incorrect password")
            if len(newpassword) < 8:
                return apology(400, "Password not allowed")
            if newpassword != confirmation:
                return apology(400, "Password do not match")
            db.execute("UPDATE users SET hash=? WHERE id=?",
                       generate_password_hash(newpassword), session['user_id'])
        return redirect("/")
    else:
        user = db.execute("SELECT name FROM users WHERE id=?", session['user_id'])[0]
        return render_template("setting.html", user=user)


""" Logout the user """


@sio.event
@login_required
def logout():
    session.clear()


""" Deactive the account """


@sio.event
@login_required
def deactivate():
    db.execute("DELETE FROM users WHERE id=?", session['user_id'])
    session.clear()


""" Establish a socketio connection """
if __name__ == '__main__': 
    sio.run(app, debug=True)
