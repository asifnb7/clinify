def get_website_user_home_page(user):
    """Route guests to the public Clovel landing page and authenticated users to the app."""
    return "index" if user == "Guest" else "clinify_root_redirect"
