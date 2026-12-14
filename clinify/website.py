def get_website_user_home_page(user):
    """Route guests through Frappe login and authenticated users via redirect."""
    return "login" if user == "Guest" else "clinify_root_redirect"
