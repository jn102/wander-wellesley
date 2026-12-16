'''Runs Wander Wellesley, a travel website for college students.
    Authors: Katie Emerson, Julia Niemann
    Date: Dec 15 2026'''
from flask import (Flask, render_template, make_response, url_for, request,
                   redirect, flash, session, send_from_directory, jsonify)
from werkzeug.utils import secure_filename
from functools import wraps
from urllib.parse import urlsplit
import requests
app = Flask(__name__)

import secrets
import cs304dbi as dbi
import db
from passlib.hash import argon2
import os

# we need a secret_key to use flash() and sessions
app.secret_key = secrets.token_hex()

app.config['UPLOADS'] = '/students/wanderw/uploads/'
app.config['MAX_CONTENT_LENGTH'] = 2*1024*1024

# configure DBI

# For Lookup, use 'wmdb'
# For CRUD and Ajax, use your personal db
# For project work, use your team db

print(dbi.conf('wanderw_db'))

# This gets us better error messages for certain common request errors
app.config['TRAP_BAD_REQUEST_ERRORS'] = True

def login_required(f):
    '''A decorator function to require login.
        Args: f, the function we're requiring login for.
        Returns: the function to be executed with the login requirement.
        Code by Scott Anderson.'''
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'uid' not in session:
            flash('Login is required for this feature.')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def valid_url(url):
    '''Attempts to check if a URL is valid by sending a request to it and verifying
        that it uses HTTP/HTTP and has a domain name/IP. This is a very crude
        way of doing it; it only checks very basic things. It sends a GET request that
        times out after 2 seconds to the URL. If it fails with bad request or unauthorized
        then it will consider that an invalid URL. 403: Forbidden is allowed because some
        valid webpages block automated requests by returning 403. Only http/https is allowed.
        Args: url, the url to be verified
        Returns: True if the url was valid (ish) and False if it's not valid'''
    if url == "" or url is None:
        return True # there's not any text here, so there's nothing to click, so it's OK
    (scheme, netloc, _, _, _) = urlsplit(url)
    if scheme not in ["http", "https"] or not netloc:
        return False # not an http/https url or not containing a domain name
    try:
        response = requests.get(url, allow_redirects=True, timeout=3) # 3 s timeout
        response.close()
        # did it return a good status code? it may just be a website that blocks bot requests
        # so getting 403 is ok but something like 400: bad request would not be allowed.
        return 200 <= response.status_code < 400 or response.status_code == 403 
    except requests.RequestException:
        return False

@app.route('/')
def index():
    '''Args: None.
    Renders the homepage. Does not require login.
    Returns: Homepage.'''
    return render_template('main.html', page_title='Home Page')

@app.errorhandler(413)
def too_large(e):
    '''Args: e, the error message.
        Handles the error when a file uploaded to a review is too large.
        It redirects directly to the homepage. The review is not added.
        Returns: redirect to home'''
    flash("File too large, maximum upload size is 2 MB. Review failed.")
    return redirect(url_for('index'))

@app.route('/add-establishment/', methods = ["GET", "POST"])
@login_required
def add_establishment():
    '''Args: None.
        Starts the process to an establishment to the DB based on user input. 
        Shows a form to select what kind of establishment to add. Requires login to view and submit.
        Will redirect to appropriate type of form to add further information about
        the specific type of establishment (hotel, restaurant, activity).
        Returns: On GET, a form for type of establishment.
                On POST, a redirect to the form for adding more information.
                On login error, a redirect to login.'''
    if request.method == "GET":
        return render_template('add-establishment.html', page_title = "Add Establishment")
    elif request.method == "POST":
        info = request.form
        if info["type"] == "Hotel":
            return redirect(url_for("add_hotel"))
        elif info["type"] == "Restaurant":
            return redirect(url_for("add_restaurant"))
        elif info['type'] == "Activity":
            return redirect(url_for("add_activity"))

@app.route('/add-restaurant/', methods = ["GET", "POST"])
@login_required
def add_restaurant():
    ''' Args: None.
        Adds a restaurant to the restaurant table based on input. Requires login.
        Returns: on GET, the add-restaurant form. On POST, a redirect to view the establishment.
                on login error, redirect to the login page.'''
    if request.method == "GET":
        return render_template("add-restaurant.html", page_title = "Add Restaurant")
    else:
        info = request.form
        # try to validate URL: definitely not 100% but will block some bad stuff
        if 'website' in info:
            if not valid_url(info['website']):
                flash('URL invalid. Failed to add restaurant.')
                return redirect(url_for('index'))
        with dbi.connect() as conn:
            eid=db.add_restaurant(conn, info, session['uid'])
        flash(f'Restaurant added. To update the information, select update establishment.')
        return redirect(url_for("view_establishment", eid=eid))

@app.route('/add-hotel/', methods = ["GET", "POST"])
@login_required
def add_hotel():
    '''Args: None.
        Adds a hotel to the hotel table based on input. Must be logged in to view the form and to submit.
        Returns: on GET, the add-hotel form. on POST, redirect to establishment's view page.
            on login error, redirect to the login page.'''
    if request.method == "GET":
        return render_template("add-hotel.html", page_title = "Add Hotel")
    else:
        info = request.form
        if 'website' in info:
            # try to validate URL: definitely not 100% but will block some bad stuff
            if not valid_url(info['website']):
                flash('URL invalid. Failed to add hotel.')
                return redirect(url_for('index'))
        with dbi.connect() as conn:
            eid = db.add_hotel(conn, info, session['uid'])
        flash(f'Hotel added. To update the information, select update establishment.')
        return redirect(url_for("view_establishment", eid=eid))

@app.route('/add-activity/', methods = ["GET", "POST"])
@login_required
def add_activity():
    '''Args: None.
        Adds an activity to the activity table based on input. Requires login to view and to submit.
        Returns: On GET, add-activity form. On POST, redirects to view establishment page.
        on login error, redirect to the login page.'''
    if request.method == "GET":
        return render_template("add-activity.html", page_title = "Add Activity")
    else:
        info = request.form
        if 'website' in info:
            # try to validate URL: definitely not 100% but will block some bad stuff
            if not valid_url(info['website']):
                flash('URL invalid. Failed to add activity.')
                return redirect(url_for('index'))
        with dbi.connect() as conn:
            eid = db.add_activity(conn, info, session['uid'])
        flash(f'Activity added. To update the information, select update establishment.')
        return redirect(url_for("view_establishment", eid=eid))

@app.route('/add-itinerary/', methods=["GET", "POST"])
@login_required
def add_itinerary():
    '''Args: None
        Adds an itinerary to the table. The itinerary will be empty, but it will
        have a name, season, place, etc. The user can then go to establishment pages
        to add places to their itinerary.
        Returns: on GET, add-itinerary form. On POST, redirects to view itinerary page.
            on login error, redirect to the login page.'''
    if request.method == 'GET':
        return render_template('add-itinerary.html', page_title = "Add Itinerary")
    elif request.method == 'POST':
        info = request.form
        uid = session['uid']
        with dbi.connect() as conn:
            iid = db.add_itinerary(conn, info, uid)
        flash(f'Itinerary {info['name']} added successfully')
        return redirect(url_for("itinerary", iid=iid))

@app.route('/itinerary/<iid>')
def itinerary(iid):
    '''Args: iid : int, the ID for the itinerary.
        View an existing itinerary based on its iid
        Returns: the view-itinerary page for that itinerary. on login error, redirects to the login page.'''
    with dbi.connect() as conn:
        info, places = db.get_itinerary_info(conn, iid)
    if not info:
        flash('No itinerary with that id')
        return redirect(url_for('index'))
    return render_template('view-itinerary.html', itinerary=info, 
                            places=places, page_title = info['name'])

@app.route('/create-account/', methods = ['GET', 'POST'])
def create_account():
    '''Args: None
        Creates an account with name, email, and password if email is 
        new and a Wellesley email. On success, logs in the new user.
        Returns: On GET, returns create account form.
            On POST success, returns to home. For a duplicate email error, returns to login
            with a flashed message. For incorrect email type error, returns to create-account form.'''
    if request.method == 'GET':
        return render_template('createAccount.html', page_title='Create Account')
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        password = argon2.hash(password)
        if not email.endswith("@wellesley.edu"):
            flash("Must use a Wellesley Email")
            return render_template('createAccount.html', page_title='Create Account')
        else:
            with dbi.connect() as conn:   
                if not db.validate_email(conn, email):
                    flash("There is already an account for " + email)
                    return redirect(url_for('login'))
                uid = db.add_account(conn, email, name, password)
            session['uid'] = uid
            session['name'] = name
            session['logged_in'] = True
            flash(f"Account created for {email} with UID = {uid}. You have been logged in.")
            return redirect(url_for('index'))

@app.route('/view-itineraries/')
@login_required
def view_itineraries():
    '''Args: None
        Renders a list of the logged in user's itineraries. Requires login.
        Returns: On success, a page with a list of the itineraries.
                On login error, redirects to login.'''
    with dbi.connect() as conn:
        # the '%' symbols are to select itineraries from any city and country.
        itineraries = db.get_itineraries(conn, session['uid'], '%', '%')
    return render_template('view-itineraries.html', 
                            itineraries=itineraries, page_title="View Itineraries")

@app.route('/review/<eid>', methods = ['GET', 'POST'])
@login_required
def add_review(eid):
    '''Args: eid : int, the ID for the establishment.
        Adds a review based on user input for the establishment with the eid. Requires login.
        Each user can review an establishment multiple times, in case their experience changes.
        Returns: On GET, the add review form. On POST, redirects to the view establihsment page.
                On establishment not found error, redirects home. On login error, redirects to login.'''
    with dbi.connect() as conn:
        if not db.get_establishment(conn, eid):
            flash('Establishment does not exist.')
            return redirect(url_for('index'))
    if request.method == 'GET':
        return render_template('review.html', eid = eid, page_title = "Add Review")
    if request.method == 'POST':
        user = session.get('uid')
        stars = request.form.get('rating')
        price = request.form.get('price')
        body = request.form.get('comments')
        date_visited = request.form.get('date_visited')
        with dbi.connect() as conn:
            rid = db.add_review(conn, eid, user, stars, price, body, date_visited)
            if request.files['pic']:
                f = request.files['pic']
                user_filename = f.filename
                ext = user_filename.split('.')[-1]
                filename = secure_filename(f'review{rid}.{ext}')
                pathname = os.path.join(app.config['UPLOADS'],filename)
                f.save(pathname)
                os.chmod(pathname, 0o444)
                db.add_review_image(conn, filename, rid)
        return redirect(url_for('view_establishment', eid=eid))

@app.route('/establishment/<eid>')
def view_establishment(eid):
    '''Args: eid : int, the ID for the establishment.
        To view the establishment details. There are different HTML templates based
            on establishment type. Does not require login.
        Returns: Returns the rendered page for the establishment. 
                Redirects to home if no such establishment exists.'''
    with dbi.connect() as conn:
        # this connection serves both to get establishment and type-specific info
        # it is used until this block closes, there's just a lot of conditions to cover
        info = db.get_establishment_info(conn, eid)
        if info:
            if info['type'] == 'Hotel':
                hotel = db.get_hotel_info(conn, eid)
                return render_template('hotel.html', establishment = info, 
                                       page_title = info['name'], hotel=hotel)
            if info['type'] == 'Restaurant':
                restaurant = db.get_restaurant_info(conn, eid)
                return render_template('restaurant.html', establishment = info,
                                                       page_title = info['name'], 
                                                       restaurant=restaurant)
            if info['type'] == 'Activity':
                activity = db.get_activity_info(conn, eid)
                return render_template('activity.html', establishment = info,
                                                        page_title = info['name'], 
                                                        activity=activity)
            return render_template('establishment.html', 
                establishment = info, page_title = info['name'])
        else:
            flash("No establishment with that ID")
            return redirect(url_for('index'))

@app.route('/add-to-itinerary/<eid>', methods = ['GET', 'POST'])
@login_required
def add_to_itinerary(eid):
    '''Args: eid : int, the ID for the establishment.
        Renders the form to add the establishment with EID to an itinerary owned by the logged in 
        user for the same city and country as the establishment. City and country must be an exact match
        (though not case sensitive). For example, United States and USA are considered two different countries.
        The form will recommend the valid country names, but the city names are up to the user.
        You can only add to itineraries you created, though you can view all itineraries.
        Requires login.
        Returns: On GET, returns the add-to-itinerary form. If the user has no itineraries in this
                location, they are redirected to add_itinerary to create an itinerary.
                On POST, redirects to the view-itinerary page.
                On login error, redirects to login. On establishment not found error, redirects home.'''
    with dbi.connect() as conn:
        place = db.get_establishment_info(conn, eid)
    if not place:
        flash(f'No establishment with eid {eid}')
        return redirect(url_for('index'))
    if request.method == 'GET':
        uid = session['uid']
        with dbi.connect() as conn:
            itineraries = db.get_itineraries(conn, uid, place['city'], place['country'])
        if not itineraries:
            flash('First, create an itinerary in this city.')
            return redirect(url_for('add_itinerary'))
        return render_template('add-to-itinerary.html', itineraries = itineraries, 
                                eid=eid, page_title = "Add Establishment to Itinerary")
    elif request.method == 'POST':
        iid = request.form['itinerary']
        with dbi.connect() as conn:
            db.add_to_itinerary(conn, iid, eid)
        flash('Establishment added successfully')
        return redirect(url_for('itinerary', iid=iid))

@app.route('/search-query/')
def search_form():
    '''Args: None.
        Renders a form for search for establishment. Login not required.
        Returns: the form with various search filters.'''
    return render_template('search-establishment.html', page_title = "Search Establishments")

@app.route('/search/')
def search():
    '''Args: None.
        Handles a form for search for establishment. Login not required.
        If you go to this page without submitting the form, then you will get a list of all 
        establishments. You can submit the form with incomplete (including no) input and you 
        will still get search results.
        Returns: A page with a list of search results. The page will tell you if no results are found.
        '''
    filters = request.args.copy() # to make it mutable
    # The below filters are the REQUIRED ones for the SQL query to run at all. So, we set defaults for those.
    if 'city' not in filters or filters['city'] == "": # city left blank, or out of query string altogether
        filters['city'] = '%'
    if 'country' not in filters or filters['country'] == "": # country blank, or out of query string altogether
        filters['country'] = '%'
    if 'name' not in filters or filters['name'] == "": # name left blank, or out of query altogether
        filters['name'] = '%'
    else:
        filters['name'] = f"%{filters['name']}%" # for partial name matches
    if 'type' not in filters: # type will default to '%' if left at "choose one", so this is just if it's left out
        filters['type'] = '%'
    with dbi.connect() as conn:
        establishments = db.search_establishments(conn, filters)
    if len(establishments) == 1:
        return redirect(url_for("view_establishment", eid=establishments[0]['eid']))
    return render_template('search-results.html', establishments=establishments, 
                                        page_title = f"Establishment Search Results")

@app.route('/login/', methods=["GET", "POST"])
def login():
    '''Handles logins, rendering the login form (GET) and validating the 
        entered login in information then updating the session (POST)
        
        args: none
        
        returns:
        if GET - if the uid is already in the session, redirect to the homepage
                 otherwise render the login form
        if POST - if the email submitted doesn't have an account, redirect to create account
                  if the login information is incorrect, redirect to home
                  if the login is successful, redirect to home'''
    if 'uid' in session:
        flash("You are already logged in.")
        return redirect(url_for('index'))
    if request.method == "GET":
        return render_template('login.html', page_title = "Login")
    else:
        email = request.form.get('email')
        password = request.form.get('password')
        with dbi.connect() as conn:
            row = db.check_password(conn, email)
        if row is None:
            flash("No account with this email")
            return redirect(url_for('create_account'))
        if argon2.verify(password, row['password_hash']):
            flash("Login Successful")
            session['uid'] = row['uid']
            session['name'] = row['name']
            session['logged_in'] = True
            return redirect(url_for('index'))
        else:
            flash("Incorrect email or password")
            return redirect(url_for('index'))

@app.route('/update-establishment-ajax/<type>/<eid>', methods=['POST'])
@login_required
def update_establishment_ajax(type, eid):
    '''Updates establishment information based on user input
        This includes generic information as well as type-specific 
        (e.g. hotel/activity/restaurant) information.
        Any user can update any establishment, since our website relies
        on a Wiki-like model for data. We don't want any establishment tied
        to the activity of a single user.
        args:
            type: type of establishment you want to update
            eid: id of the establishment you want to update
        returns:
            if not logged in, redirect to login
            on invalid URL error returns a json message that indicates update failed
            on success a json message that says Establishment updated successfully'''
    info = request.form.copy() # so it is mutable
    for val in info: # for NULL values
        if info[val] == 'None':
            info[val] = None
    if 'website' in info:
        if not valid_url(info['website']):
            return jsonify({'message': 'Failed to update establishment due to invalid URL.'})
    with dbi.connect() as conn:
        db.update_establishment(conn, eid, type, info)
        return jsonify({'message': 'Establishment updated successfully.'})

@app.route('/update-establishment/<type>/<eid>')
@login_required
def update_establishment(type, eid):
    '''Renders the update establishment page based on the type of the establishment.
        Prepopulates the form with the existing data.
        args:
            type: type of establishment you want to update
            eid: id of the establishment you want to update
        
        returns:
            if the eid isn't in the database, redirect to home
            if not logged in, redirect to login
            else render the update-establishment form'''
    with dbi.connect() as conn: # this is used throughout the function, in every case of the condition
        establishment = db.get_establishment_info(conn, eid, type)
        if not establishment:
            flash('Establishment does not exist')
            return redirect(url_for('index'))
        if request.method == 'GET':
            if type == 'Hotel':
                hotel = db.get_hotel_info(conn, eid)
                return render_template('update-hotel.html', eid=eid, hotel=hotel, info=establishment, type = type, 
                                       page_title="Update Hotel")
            elif type == 'Restaurant':
                restaurant = db.get_restaurant_info(conn, eid)
                return render_template('update-restaurant.html', eid=eid, restaurant=restaurant, info=establishment, 
                                       type = type, page_title="Update Restaurant")
            elif type == 'Activity':
                activity = db.get_activity_info(conn, eid)
                return render_template('update-activity.html', eid=eid, activity=activity, info=establishment, 
                                       type = type, page_title="Update Activity")

@app.route('/delete-establishment/<eid>')
@login_required
def delete_establishment(eid):
    '''Deletes the specified establishment. A user must be logged in to delete an 
        establishment
        Any user can delete any establishment, ensuring that the data can be updated
        regardless of whether the user who created it is still active on the site.
        args: 
            eid: id of the establishment you want to delete
            
        returns:
            redirects to the home page'''
    with dbi.connect() as conn:
        if not db.get_establishment(conn, eid):
            flash('Establishment does not exist')
        else:
            db.delete_establishment(conn, eid)
            flash('Establishment deleted successfully')
    return redirect(url_for('index'))

@app.route('/reviews/<eid>')
def reviews(eid):
    '''
    renders a page with all the reviews of the given establishment
    
    args:
        eid: id for the establishment you want to see the reviews of
        
    returns:
        If the establishment doesn't exist, redirect to the home page
        Otherwise renders the template to show establishment reviews'''
    with dbi.connect() as conn:
        name = db.get_establishment_info(conn, eid)
        if not name:
            flash("No establishment with that id")
            return redirect(url_for('index'))
        reviews = db.get_reviews(conn, eid)
    name = name['name']
    uploads = app.config['UPLOADS']
    return render_template('establishment-reviews.html', reviews = reviews, 
        name = name, uploads = uploads, page_title = "Reviews")
        

@app.route('/logout/')
def logout():
    '''Clears the userid from the session
        args: 
            none
        returns: 
            redirects to the home page'''
    if 'uid' in session:
        session.clear()         
        flash('You have been logged out')
        return redirect(url_for('index'))
    else:
        flash('you are not logged in. Please login or create an account')
        return redirect( url_for('index'))

@app.route('/review-pic/<rid>')
def review_pic(rid):
    '''
        An endpoint that gets the image for the given review, if the review does not have an image,
        (or doesn't exist) then it redirects to the home page and flashes an error message
        args: 
            rid: the id number for the associated review
       returns: 
            the image for the given review'''
    with dbi.connect() as conn:
        result = db.get_review_image(conn, rid)
    if not result or not result['image']:
        flash(f'No picture for review {rid}')
        return redirect(url_for('index'))
    return send_from_directory(app.config['UPLOADS'],result['image'])
    
@app.route('/search-itineraries/') 
def search_itineraries():
    '''An endpoint to render the search itineraries form
    args: none
    Returns: renders template for the search itineraries form'''
    return render_template('search-itinerary.html', page_title='Itinerary Search')

@app.route('/itinerary-search/') 
def itinerary_search():
    '''Args: None.
        Handles a form for search for itineraries. Login not required.
        If you go to this page without submitting the form, then you will get a list of all 
        itineraries. You can submit the form with incomplete (including no) input and you 
        will still get search results.
        Returns: A page with a list of search results. The page will tell you if no results are found.
        '''
    filters = request.args.copy() # to make it mutable
    # The below filters are the REQUIRED ones for the SQL query to run at all. So, we set defaults for those.
    if 'city' not in filters or filters['city'] == "": # city left blank, or out of query string altogether
        filters['city'] = '%'
    if 'country' not in filters or filters['country'] == "": # country blank, or out of query string altogether
        filters['country'] = '%'
    if 'season' not in filters: # season will default to '%' if left at "choose one", so this is just if it's left out
        filters['season'] = '%'
    with dbi.connect() as conn:
        itineraries = db.search_itineraries(conn, filters)
    if len(itineraries) == 1:
        return redirect(url_for("itinerary", iid=itineraries[0]['iid']))
    return render_template('search-itinerary-results.html', itineraries=itineraries, 
                                        page_title = f"Itinerary Search Results")


if __name__ == '__main__':
    import sys, os
    if len(sys.argv) > 1:
        # arg, if any, is the desired port number
        port = int(sys.argv[1])
        assert(port>1024)
    else:
        port = os.getuid()
    app.debug = True
    app.run('0.0.0.0',port)