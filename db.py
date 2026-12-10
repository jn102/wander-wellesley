'''Provides database functions for the Wander Wellesley app, in the wanderw_db database.
    All functions accept an argument conn; this is a connection to the wanderw_db database.
    Authors: Julia Niemann and Katie Emerson
    Date: Dec 7 2026'''
import cs304dbi as dbi

def get_establishment(conn, eid):
    '''Args: eid : int, the ID of the establishment.
        Checks if an establishment with eid exists. This
        is used when no establishment information is needed, but 
        we have to check if the establishment ID provided is a valid one.
        Returns: True if the establishemnt exists, False otherwise.'''
    with dbi.dict_cursor(conn) as curs:
        query = '''SELECT eid FROM establishment WHERE eid=%s'''
        curs.execute(query, [eid])
        if curs.fetchone() is not None:
            return True
        else:
            return False

def add_establishment(conn, info, uid):
    '''Args: info, the establishment's basic information (name, location, website, description),
                and uid, the ID of the user adding the establishment.
        A helper function which adds an establishment to the establishment table. This is used
        only internally within db.py.
        Returns: the establishment's ID in the establishment table.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO establishment (name, type, website, country, city, description, addedby)
                    VALUES (%s, %s, %s, %s, %s, %s, %s);''', 
                    [info['name'], info['type'], info['website'], info['country'],
                             info['city'], info['description'], uid])
        conn.commit()
        return curs.lastrowid

def add_restaurant(conn, info, uid):
    '''Args: info, the restaurant's information; uid, the ID for the user adding the establishment
        Adds a restaurant to the establishment and restaurant tables.
        Returns: the ID of the restaurant in the establishment table.'''
    eid = add_establishment(conn, info, uid)
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO restaurant (eid, cuisine, reservations, outdoor_seating, credit_card, hours)
                    VALUES (%s, %s, %s, %s, %s, %s);''', 
                    [eid, info['cuisine'], info['reservations'], info['outdoors'],
                             info['credit'], info['hours']])
        conn.commit()
    return eid

def add_hotel(conn, info, uid):
    '''Args: info, the hotel's information; uid, the ID for the user adding the establishment
            Adds a hotel to the establishment and hotel tables.
            Returns: the ID of the hotel in the establishment table.'''
    eid = add_establishment(conn, info, uid)
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO hotel (eid, gym, breakfast, pool, laundry, check_in_time, check_out_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)''', 
                    [eid, info["gym"], info["breakfast"], info["pool"], info["laundry"],
                             info["checkin"], info["checkout"]])
        conn.commit()
        return eid

def add_activity(conn, info, uid):
    '''Args: info, the activity's information; uid, the ID for the user adding the establishment
            Adds an activity to the establishment and activity tables.
            Returns: the ID of the activity in the establishment table.'''
    eid = add_establishment(conn, info, uid)
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO activity (eid, hours, outdoors, student_discount, ticket)
                    VALUES (%s, %s, %s, %s, %s)''', 
                    [eid, info["hours"], info["outdoors"], info["student_discount"], info["ticket"]])
        conn.commit()
        return eid

def add_account(conn, email, name, password):
    '''Args: email, the user's email; name, the user's name; password, the user's password hash
        Adds an account to the user table. The password is passed as a hash, not in plaintext.
        Returns: the ID of the user in the user table.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO user(email, name, password_hash)
                                    VALUES(%s, %s, %s)''',
                                    [email, name, password])
        conn.commit()
        return curs.lastrowid

def validate_email(conn, email):
    '''Args: email, the email address from the user.
        Checks if an email is valid for a new account (i.e. not already in the table)
        Returns: False if the email exists in the table, True otherwise.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''select email from user
                        where email = %s''',
                        [email])
        if curs.fetchone():
            return False
        else:
            return True

def add_itinerary(conn, info, uid):
    '''Args: info, the itinerary's information (location, season, name); uid,
                the id of the user creating the itinerary.
        Adds an itinerary to the itinerary table.
        Returns: iid, the itinerary's ID in the table.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO itinerary(city, country, season, name, user)
                       VALUES(%s, %s, %s, %s, %s)''',
                     [info['city'], info['country'], info['season'], info['name'],
                       uid])
        conn.commit()
        return curs.lastrowid
        
def get_establishment_info(conn, eid, type=None):
    '''Args: eid, the ID of the establishment in the table;
                type, the type of the establishment (default None)
        Gets an establishment's info by EID and optionally type.
            Type is used only in the update-establishment methods, where 
            the form will only work if the establishment ID and type specified match.
        Returns: the eid, name, type, website, location, description,
                    addedby, avgrating, and avgprice of the establishment.'''
    with dbi.dict_cursor(conn) as curs:
        if type is None:
            curs.execute('''select eid, name, type, website, country, city, description, addedby, avgrating, avgprice
                        from establishment
                        where eid = %s''',
                        [eid])
        else:
            # used for update-establishment, where type is provided
            curs.execute('''select eid, name, type, website, country, city, description, addedby, avgrating, avgprice
                        from establishment
                        where eid = %s
                        and type = %s''',
                        [eid, type])
        return curs.fetchone()

def get_hotel_info(conn, eid):
    '''Args: eid, the establishment ID
        Fetches information about a hotel from the hotel table by eid.
        Returns: all information about the hotel.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''SELECT eid, gym, breakfast, pool, laundry, check_in_time, check_out_time
                        FROM hotel 
                        WHERE eid = %s''', [eid])
        return curs.fetchone()

def get_restaurant_info(conn, eid):
    '''Args: eid, the establishment ID
        Fetches information about a restaurant from the restaurant table by eid.
        Returns: all information about the restaurant.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''SELECT eid, cuisine, reservations, outdoor_seating, credit_card, hours 
                        FROM restaurant 
                        WHERE eid = %s''', [eid])
        return curs.fetchone()

def get_activity_info(conn, eid):
    '''Args: eid, the establishment ID
            Fetches information about an activity from the activity table by eid.
            Returns: all information about the activity.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''SELECT eid, hours, outdoors, student_discount, ticket 
                        FROM activity 
                        WHERE eid = %s''', [eid])
        return curs.fetchone()

def add_review(conn, eid, user, stars, price, body, date_visited):
    '''Args: eid, the establishment id; user, user ID; stars, the rating; 
            price, the price level; body, the description of the review; date_visited,
            the date the user visited.
        Adds a review of an establishment. Records who submitted the review as well 
        as the date it was submitted (via the CURRENT_DATE value in SQL). Updates the 
        avg rating and avg price of the establishment in the establishment table.
        Returns: the review ID in the review table.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO review (eid, user, stars, price,
                    review_body, date_added, date_visited)
                        VALUES (%s, %s, %s, %s, %s, CURRENT_DATE, %s)''', 
                        [eid, user, stars, price, body, date_visited])
        update_establishment_rating_price(conn, eid)
        conn.commit()
    return curs.lastrowid

def update_establishment_rating_price(conn, eid):
    '''Args: eid
        Calculates the average rating and average price level
        from reviews about an establishment. Updates the avg values
        in the table.
        Returns: nothing.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''select AVG(stars) as r_avg, AVG(price) as p_avg 
                        from review
                        where eid = %s''',
                        [eid])
        result = curs.fetchone()
        avgrating = result['r_avg']
        avgprice = result['p_avg']
        curs.execute('''UPDATE establishment SET avgrating = %s, avgprice = %s WHERE eid = %s''',
                     [avgrating, avgprice, eid])
        conn.commit()
    
def get_itinerary_info(conn, iid):
    '''Returns information about an itinerary (dict) and a list of places
        associated with that itinerary (dict) by iid.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''select user, iid, country, city, season, name 
                        from itinerary
                        where iid = %s''',
                        [iid])
        info = curs.fetchone()
        if not info:
            return None, None
        curs.execute('''SELECT establishment.eid as eid, establishment.name as name, type, 
                        establishment.city as city, establishment.country as country 
                        FROM establishment
                        INNER JOIN visit USING (eid)
                        INNER JOIN itinerary USING (iid)
                        WHERE iid = %s''',
                        [iid])
        places = curs.fetchall()
        return info, places

def get_itineraries(conn, uid, city, country):
    '''Args: uid, the user's ID; city, the city of the itinerary;
            country, the country of the itinerary
        Gets list of itineraries owned by a user in a certain location
        Returns: details about itineraries owned by the given user
                and in the specified city and country'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''SELECT iid, name, city, country FROM 
                    itinerary WHERE user=%s AND city LIKE %s AND country LIKE %s''', 
                     [uid, city, country])
        return curs.fetchall()

def add_to_itinerary(conn, iid, eid):
    '''Args: iid, the itinerary's ID; eid, the establishment ID
        Adds an item into the visit table. This effectively adds the establishment
        with eid to the itinerary with iid. 
        Returns: nothing.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''INSERT INTO visit(iid, eid) VALUES (%s, %s)''',
                     [iid, eid])
        conn.commit()

def check_password(conn, email):
    '''Args: email, the user's email address
        Gets the password hash, uid, and name for a user with 
        a given email address.
        Returns: the user's id, password hash, and name'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''select uid, password_hash, name
                            FROM user
                            WHERE email = %s''',
                            [email])
        return curs.fetchone()
        
def delete_establishment(conn, eid):
    '''Args: eid, the establishment's ID
        Deletes an establishment from the establishment table, as well as 
        the specific type table (hotel, restaurant, activity)
        Assumes that the establishment exists in the table; if it does not,
        then this function will throw an error because curs.fetchone() will
        be None.
        Returns: nothing.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''SELECT type FROM establishment WHERE eid=%s''', [eid])
        type = curs.fetchone()['type']
        if type == 'Hotel':
            curs.execute('''DELETE FROM hotel WHERE eid=%s''', [eid])
        elif type == 'Restaurant':
            curs.execute('''DELETE FROM restaurant WHERE eid=%s''', [eid])
        elif type == 'Activity':
            curs.execute('''DELETE FROM activity WHERE eid=%s''', [eid])
        conn.commit()
        curs.execute('''DELETE FROM establishment WHERE eid=%s''', [eid])
        conn.commit()

def update_establishment(conn, eid, type, info):
    '''Args: eid, the establishment ID; type, the establishment type; info, the new information about the 
        establishment
        Updates an establishment's website, name, and description. Calls a helper to update its type-specific
        information.
        Returns: nothing.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''UPDATE establishment SET website = %s, name = %s, description = %s
                        WHERE eid = %s''',
                     [info['website'], info['name'], info['description'], eid])
        if type == 'Hotel':
            update_hotel(conn, eid, info)
        elif type == 'Restaurant':
            update_restaurant(conn, eid, info)
        elif type == 'Activity':
            update_actvity(conn, eid, info)
        conn.commit()

def update_hotel(conn, eid, info):
    '''Args: eid, the establishment ID; info, the new establishment values
        Updates an existing hotel with (eid)'s information in the hotel table.
        Returns: nothing.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''UPDATE hotel SET gym = %s, breakfast = %s, pool = %s, laundry = %s, check_in_time = %s,
                            check_out_time = %s WHERE eid=%s''',
                        [info['gym'], info['breakfast'], info['pool'], info['laundry'], info['checkin'],
                         info['checkout'], eid])
        conn.commit()

def update_restaurant(conn, eid, info):
    '''Args: eid, the establishment ID; info, the new establishment values
        Updates an existing restaurant with (eid)'s information in the restaurant table.
        Returns: nothing.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''UPDATE restaurant SET cuisine = %s, reservations = %s, outdoor_seating = %s, 
                        credit_card = %s, hours = %s WHERE eid = %s''', [info['cuisine'], info['reservations'],
                        info['outdoors'], info['credit'], info['hours'], eid])
        conn.commit()

def update_actvity(conn, eid, info):
    '''Args: eid, the establishment ID; info, the new establishment values
        Updates an existing activity with (eid)'s information in the activity table.
        Returns: nothing'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''UPDATE activity SET hours = %s, outdoors=%s, student_discount=%s, ticket=%s WHERE eid=%s''', 
                        [info['hours'], info['outdoors'], info['student_discount'],
                        info['ticket'], eid])
        conn.commit()

def get_reviews(conn, eid):
    '''Args: eid, the establishment ID
        Returns a list of reviews and their details for an establishment.
        It includes the name of the user who created the review. All reviews
        must have an associated user; if for some reason a review does not, it 
        will be left out of this list.
        Returns: a list of reviews for the establishment.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''SELECT  name, review_body, 
                        price, stars, image, date_added, 
                        date_visited, rid
                        FROM review inner join user on (user = uid)
                        WHERE eid = %s''',
                        [eid] )
        return curs.fetchall()

def search_establishments(conn, filters):
    '''Args: filters, a list of filters to use when searching
        Searches through establishments to find ones matching a list of filters.
        City, country, type, and name are required, but they can be '%' to match
        any value in that column. Avgprice and avgrating are optional. Avgprice
        is always an integer value, and avgrating is the minimum allowed avgrating.
        If avgrating is included, results are ordered by ascending avg rating.
        Returns: a list of establishments and their details that match the filters.'''
    with dbi.dict_cursor(conn) as curs:
        if 'avgprice' not in filters and 'avgrating' not in filters:
            curs.execute('''SELECT eid, name, type, website, country, city, description, addedby, avgprice, avgrating
                                FROM establishment
                                WHERE city LIKE %s
                                AND country LIKE %s
                                AND type LIKE %s
                                AND name LIKE %s''', 
                                [filters['city'], filters['country'], filters['type'], filters['name']])
        elif 'avgprice' not in filters:
            # then avgrating is in filters
            curs.execute('''SELECT eid, name, type, website, country, city, description, addedby, avgprice, avgrating
                                FROM establishment
                                WHERE city LIKE %s
                                AND country LIKE %s
                                AND type LIKE %s
                                AND name LIKE %s
                                AND avgrating >= %s
                                ORDER BY avgrating''', 
                                [filters['city'], filters['country'], filters['type'], filters['name'],
                                 filters['avgrating']])
        elif 'avgrating' not in filters:
            # then avgprice is in filters
            curs.execute('''SELECT eid, name, type, website, country, city, description, addedby, avgprice, avgrating
                                FROM establishment
                                WHERE city LIKE %s
                                AND country LIKE %s
                                AND type LIKE %s
                                AND name LIKE %s
                                AND (avgprice = %s)''', 
                                [filters['city'], filters['country'], filters['type'], filters['name'],
                                 filters['avgprice']])
        else:
            curs.execute('''SELECT eid, name, type, website, country, city, description, addedby, avgprice, avgrating
                    FROM establishment
                    WHERE city LIKE %s
                    AND country LIKE %s
                    AND type LIKE %s
                    AND name LIKE %s
                    AND (avgprice = %s)
                    AND (avgrating >= %s)
                    ORDER BY avgrating''', 
                    [filters['city'], filters['country'], filters['type'], filters['name'], 
                     filters['avgprice'], filters['avgrating']])
        return curs.fetchall()

def search_itineraries(conn, filters):
    '''Args: filters, the filters to search itineraries with
        Searches itineraries based on city, country, and season. All
        are required but a default value of '%' may be used for any filter
        to match all itineraries (essentially equivalent to leaving a 
        filter out)
        Returns: all itineraries matching the filters.'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''SELECT iid, country, city, season, name
                FROM itinerary
                WHERE city LIKE %s
                AND country LIKE %s
                AND season LIKE %s''', 
                [filters['city'], filters['country'], filters['season']])
    return curs.fetchall()

def get_review_image(conn, rid):
    '''Function to get the image filename for a given review
        args: rid - id for the review
        returns: if no review with that id returns None
                otherwise returns dict with database value for the image column 
                (None if no image in the database)
                '''
    with dbi.dict_cursor(conn) as curs:
        numrows = curs.execute('''select image from review where rid = %s''', [rid])
        if numrows == 0:
            return None
        return curs.fetchone()

def add_review_image(conn, filename, rid):
    '''Adds an image to the given review (by putting the filename in the database)
        args: filename - name of the image file
              rid - id for the review
        returns: nothing'''
    with dbi.dict_cursor(conn) as curs:
        curs.execute('''UPDATE review 
                        SET image = %s
                        WHERE rid = %s''', 
                        [filename, rid])
        conn.commit()


