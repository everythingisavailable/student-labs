"""Exact structured retrieval, not dense embeddings: three short regulations."""
def find_policy(policies, tenant, category, risk):
    return next((p for p in policies if p['tenant']==tenant and p['category']==category and p['risk']==risk),None)
