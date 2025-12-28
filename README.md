 # ArgueBook
### Video Demo:  [ArgueBook](https://www.youtube.com/watch?v=O_3ggSCMxio)
## Description:
Whether a user wants to chat privately with his friend, send a message to all friends, comment on a post of his friend or add his picture he can all do this dynamically with ArgueBook.
## Argue.db
The database has following Tables with every foreign key on update/delete cascade mode
<pre>
users      Contains all users
feed       Contains all post
friends    Contains all users and there friends
requests   Contains all users friend requests
chats      Contains all private chats
comments   Contains all comments on all posts
likes      Contains who have liked a post
</pre>
## Styles.css
All the styling is implemented in this file while maintining responsiveness. Style is also added to the scrollbar.
## Templates
### layout.html
This file contains the navigation bar and has links to all pages of the website in it. It also utilizes jinja so other pages can extend this file and place there code here. If a user isnt logged in, it shows login/register button else it shows links to all the pages in sit. Socketio event is also triggered in Javascript.
### register.html
This file contains bootstrap forms which displays all details on the page with a stylish css. If user enters something incorrect an error will be generated otherwise he'll be registered.
### login.html
This file displays the same thing as in register.html except it has two input fields and if user enters correct detail he is logged in.
### home.html
In this page user can enter text and display it on screen of all his friends with the time of post and picture of user dynamically. This behaviour works by sending a socketio event to the server with the message of user which emits back all the necessary information to display on the page. User can like his post or his friends and also comment on them.
### comments.html
The comments on a user post and the post itself are displayed on this page which also shows dynamic behaviour by utilizing websockets to establish bicommunication with server.
### people.html
All the users that can be added as friend are displayed here. The user can send freind request to anyone by clicking the Add friend button which will then sends a socketio event to server so it can update the database. If there are no friends than a simple message would be displayed.
### request.html
All the request sent to a user are displayed here. If there are no request a relevant message would be shown else if there is any request then they can be accepted or declined and upon click the request of the person is removed without the need to reload.
### profile.html
User name, profile picture and all posts are displayed in this html file. User can change his profile picture by selecting a picture from his device and then clicking upload which will emit image details to the server side and wait for the server response while a loading icon will be shown to user until a link from server is received by the socketio event.
### chats.html
All freinds are shown on the left side of the page in this html and if a friend is clicked a function gets triggered which dynamically gets all the chat from server and show it on the screen. Similarly, if both of the friends are chatting there message will be dynamically recieved to each other due to birdirectional communication setup.
### setting.html
This section displays username and allows change of username, password, deactivation of account and logout. Clicking on change username or password results in appearing of a form with which user can change his information. In case of deactivate an alert appears and all the data of user is removed.
### apology.html
This page is shown only to display an error message when a mistake happens on user end.
## App.py
This file contains all the server side code that utilizes flask and flasksocketio to return information to client side. A websocket connetion is initialized and is used in the program.\
There is a **login_required** function that checks if a user is logged in and every function that requires login is wrapped inside it. The apology function returns **apology.html** to display error when called.\
Whenever user is active he is entered into his own room whose value corresponds to the user id in the database and when inactive, he is removed from room.\
Register function registers user into the database while login function checks the database for verification and then logs in the user.
After logging in user can post, addfriend, accept requests, like, chat , add profile picture and change settings. The people function returns the list of all users that can be added while addfriend functions get triggers when a friend is added which adds the request to database. Similary, request function returns request while accept/delete function accepts/deletes the request.\
Home function returns all the post to html and the newpost function sends the new post to every online friend's homepage. Upon clicking comment icon, comments function return all the comments on that post and remembers who's seeing comments of which post with the help of database. The newcomment function upon recieving a comment updates the database and sends the comment to everyone who's on the comment page. newlike function updates the like of a post while ensuring one like by one user per post only.\
User's picture, name and his post in his profile are sent to client side by the profile function. When user uploads a profile picture the newpicture functions stores that image to cloud and returns the link.\
Chat function returns all freinds name to clientside and if a friend name is clicked startChat gets triggered and returns all the chat history while newMessage is triggered when someone sends a message and it then stores the message to database and emits back the message to the active people in the chats dynamically.\
Username and password are changed in settings function and user settings are also displayed. Lastly logout function logouts the user by clear his session and deactivate function remove the account.
## Helpers.py
With this file profile picture is uploaded to **cloudinary** database and an https link of the picture is returned.

