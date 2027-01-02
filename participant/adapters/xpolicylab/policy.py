"""Load one XPolicyLab model in the SDK's offline policy process."""
from xpl_bridge import XPolicyAdapter
from xpl_factory import build_model, reset_model


def make_policy(weights, runtime):
    return XPolicyAdapter(build_model(weights, runtime), reset_model)
