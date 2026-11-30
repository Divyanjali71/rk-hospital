class SessionTrackerMiddleware:
    """Stores session based information: pages viewed and the 5 most recent pages."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if not path.startswith(("/static/", "/media/", "/admin/")) and request.method == "GET":
            request.session["page_views"] = request.session.get("page_views", 0) + 1
            recent = request.session.get("recent_pages", [])
            if not recent or recent[0] != path:
                recent.insert(0, path)
            request.session["recent_pages"] = recent[:5]
        return self.get_response(request)
