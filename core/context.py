def hospital(request):
    return {
        "HOSPITAL": {
            "name": "RK Hospital",
            "address": "HR Layout, Visakhapatnam",
            "email": "veda@gmail.com",
            "phone": "9845678901",
        },
        "page_views": request.session.get("page_views", 0),
        "recent_pages": request.session.get("recent_pages", []),
    }
