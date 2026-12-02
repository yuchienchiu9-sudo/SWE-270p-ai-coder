# Name: Yu-Chien Chiu
# Student ID: 56176405
# Name: Mars Huang
# Student ID: 79666292
"""User-facing MCP-powered QuickDelivery demo. Run: streamlit run quickdelivery/app.py"""
import uuid
from pathlib import Path
import sys

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quickdelivery.mcp_client import call_tool
from quickdelivery.service import DESTINATIONS

st.set_page_config(page_title="QuickDelivery · MCP", page_icon="🍔", layout="wide")
if "qd_session" not in st.session_state:
    st.session_state.qd_session = uuid.uuid4().hex
if "qd_trace" not in st.session_state:
    st.session_state.qd_trace = []


def tool(name, **arguments):
    """Call a QuickDelivery MCP tool, record its trace in the session state and return the result."""
    result, trace = call_tool(name, **arguments)
    st.session_state.qd_trace.extend(trace)
    return result


st.title("🍔 QuickDelivery — MCP-powered delivery")
st.caption("Demo restaurants, simulated routes/ETA and simulated checkout. No real payment or delivery.")
restaurants_tab, cart_tab, orders_tab, assistant_tab, trace_tab = st.tabs(["Restaurants", "Cart & checkout", "Orders", "AI recommendation", "MCP trace"])

with restaurants_tab:
    try:
        restaurants = tool("list_restaurants")
        for restaurant in restaurants:
            with st.expander(f"{restaurant['name']} · {restaurant['cuisine']} · ⭐ {restaurant['rating']}"):
                menu = tool("get_menu", restaurant_id=restaurant["id"])
                for item in menu["items"]:
                    c1, c2, c3 = st.columns([4, 1, 1])
                    c1.write(f"**{item['name']}** — ${item['price']:.2f} · {item['description']}")
                    qty = c2.number_input("Qty", min_value=1, max_value=20, key=f"qty_{item['id']}")
                    if c3.button("Add", key=f"add_{item['id']}"):
                        try:
                            tool("add_to_cart", session_id=st.session_state.qd_session, restaurant_id=restaurant["id"], item_id=item["id"], quantity=int(qty))
                            st.success("Added to cart")
                        except Exception as exc:
                            st.error(str(exc))
    except Exception as exc:
        st.error(f"MCP server error: {exc}")

with cart_tab:
    try:
        cart = tool("get_cart", session_id=st.session_state.qd_session)
        if not cart["items"]:
            st.info("Your cart is empty.")
        else:
            st.subheader("Your cart")
            for item in cart["items"]:
                with st.container(border=True):
                    item_info, item_total = st.columns([4, 1])
                    item_info.markdown(f"**{item['name']}**")
                    item_info.caption(f"${item['price']:.2f} × {item['quantity']}")
                    item_total.markdown(f"**${item['subtotal']:.2f}**")
        st.metric("Total", f"${cart['total']:.2f}")
        if st.button("Clear cart"):
            tool("clear_cart", session_id=st.session_state.qd_session)
            st.rerun()
        if cart["items"]:
            st.warning("Demo checkout only: no payment is collected.")
            if st.button("Confirm simulated order", type="primary"):
                order = tool("place_order", session_id=st.session_state.qd_session, confirmed=True)
                st.success(f"Order {order['order_id']} placed (simulation)")
    except Exception as exc:
        st.error(str(exc))

with orders_tab:
    try:
        orders = tool("list_orders", session_id=st.session_state.qd_session)
        if not orders:
            st.info("You have no orders yet.")
        else:
            st.subheader("Your orders")
            status_icons = {"Pending": "🕒", "Preparing": "👨‍🍳", "Delivering": "🚲", "Delivered": "✅"}
            for order in orders:
                with st.container(border=True):
                    order_info, order_total = st.columns([4, 1])
                    order_info.markdown(f"**Order {order['order_id']}**")
                    order_info.caption(f"Restaurant ID: {order['restaurant_id']}")
                    order_info.write(f"{status_icons.get(order['status'], '📦')} **{order['status']}**")
                    order_total.metric("Total", f"${order['total']:.2f}")
        st.caption("Statuses progress every 10 seconds when the page refreshes.")
    except Exception as exc:
        st.error(str(exc))

with assistant_tab:
    st.write("Restaurant Agent finds matching menu items; Delivery Agent compares simulated ETA via MCP tools.")
    preference = st.text_input("What would you like?", value="Something spicy and affordable")
    budget = st.number_input("Maximum item price ($)", 1.0, 100.0, 20.0)
    destination = st.selectbox("Demo destination", list(DESTINATIONS))
    if st.button("Ask two AI agents", type="primary"):
        try:
            from quickdelivery.agents import recommend_food
            with st.spinner("Consulting restaurant and delivery agents..."):
                reply = recommend_food(preference, budget, destination)
            st.session_state.qd_trace.extend(reply["trace"])
            if not reply["recommendations"]:
                st.info("No dishes match your preferences and budget.")
            else:
                st.subheader("Recommended dishes")
                for item in reply["recommendations"]:
                    with st.container(border=True):
                        dish_info, dish_price = st.columns([4, 1])
                        dish_info.markdown(f"**{item['name']}**")
                        dish_info.caption(f"{item['restaurant']} · {item['description']}")
                        dish_info.write(f"🚲 Estimated delivery: **{item['delivery']['estimated_minutes']} min** (simulated)")
                        dish_price.markdown(f"**${item['price']:.2f}**")
            if reply["agent_notes"]:
                with st.expander("How the AI agents decided"):
                    for note in reply["agent_notes"]:
                        st.markdown(f"**{note['agent']}**")
                        st.write(note["reason"])
            if reply["usage"]:
                with st.expander("LLM usage"):
                    for usage in reply["usage"]:
                        st.markdown(f"**{usage['agent']}**")
                        for key, value in usage.items():
                            if key != "agent":
                                st.caption(f"{key.replace('_', ' ').title()}: {value}")
            st.info("Recommendations do not place orders. Use Restaurants and confirm checkout yourself.")
        except Exception as exc:
            st.error(f"Agent request failed: {exc}")

with trace_tab:
    st.caption("Calls shown here are from the current Streamlit browser session.")
    st.json(st.session_state.qd_trace)
