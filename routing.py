def route_ticket(category, priority):
    """
    Route tickets to appropriate teams based on category and priority.
    
    Args:
        category: The ticket category (Account, Technical, Billing, Feature Request)
        priority: The ticket priority (High, Medium, Low)
    
    Returns:
        The assigned team name
    """
    # Define routing rules
    routing_rules = {
        "Medical": {
            "High": "Medical Management - Priority Team",
            "Medium": "Medical Management - Standard Team",
            "Low": "Medical Management - Standard Team"
        },
        "Account": {
            "High": "Account Management - Priority Team",
            "Medium": "Account Management - Standard Team",
            "Low": "Account Management - Standard Team"
        },
        "Technical": {
            "High": "Technical Support - Emergency Team",
            "Medium": "Technical Support - Standard Team",
            "Low": "Technical Support - Standard Team"
        },
        "Billing": {
            "High": "Billing Department - Priority Team",
            "Medium": "Billing Department - Standard Team",
            "Low": "Billing Department - Standard Team"
        },
        "Feature Request": {
            "High": "Product Team - Priority Queue",
            "Medium": "Product Team - Standard Queue",
            "Low": "Product Team - Backlog"
        }
    }
    
    # Get the team assignment, with a fallback for unknown categories
    if category in routing_rules and priority in routing_rules[category]:
        return routing_rules[category][priority]
    else:
        # Fallback for unknown category/priority combinations
        return "General Support Team"