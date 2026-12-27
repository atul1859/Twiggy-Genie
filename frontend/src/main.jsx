// import React, { useCallback, useEffect, useState } from "react";
// import { createRoot } from "react-dom/client";
// import { ChefHat, Search, ShoppingBag, Plus, Minus, X, MessageCircle, Sparkles, Truck, ShieldCheck, Clock, Menu as MenuIcon, ArrowRight, Utensils } from "lucide-react";
// import Auth from "./Auth.jsx";
// import Chat from "./Chat.jsx";
// import ProfileFields, { toProfile } from "./ProfileFields.jsx";
// import { api, session, sse } from "./api.js";
// import "./style.css";

// const STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
// const ICONS = { "North Indian": "🍛", "South Indian": "🥞", Chinese: "🥡", Italian: "🍕", Biryani: "🍚", "Street Food": "🌮", Beverages: "🥤", Desserts: "🍰" };

// function DishCard({ dish, sub, onAdd }) {
//   return <article className="food-card">
//     <div className="food-image emoji">{dish.diet === "nonveg" ? "🍗" : dish.diet === "egg" ? "🍳" : "🥗"}
//       <span className="food-tag">{dish.diet}{dish.jain_friendly ? " · Jain" : ""}</span></div>
//     <div className="food-info">
//       <div className="food-title"><h3>{dish.name}</h3><b>₹{dish.price}</b></div>
//       <p>{sub} · {dish.eta_min} min {"🌶️".repeat(dish.spice_level)}</p>
//       <button className="add-button" onClick={() => onAdd(dish)}><Plus size={16} /> Add to cart</button>
//     </div>
//   </article>;
// }

// function Browse({ onAdd }) {
//   const [filters, setFilters] = useState({ q: "", cuisine: "", veg: false, max_price: "", min_rating: "", max_eta: "" });
//   const [restaurants, setRestaurants] = useState(null);
//   const [menu, setMenu] = useState(null);
//   const [error, setError] = useState("");
//   const set = key => e => setFilters({ ...filters, [key]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

//   useEffect(() => {
//     const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v !== "" && v !== false));
//     const timer = setTimeout(() => api.get(`/api/restaurants?${query}`).then(setRestaurants).catch(e => setError(e.message)), 250);
//     return () => clearTimeout(timer);
//   }, [filters]);

//   return <section className="menu-section">
//     <div className="section-heading">
//       <div><div className="eyebrow">SAFE FOR YOUR DIET AND ALLERGIES</div><h2>Explore <span>{menu ? menu.name : "restaurants"}</span></h2></div>
//       {!menu && <div className="searchbox"><Search size={18} /><input value={filters.q} onChange={set("q")} placeholder="Search dishes..." /></div>}
//     </div>
//     {!menu && <div className="category-row">
//       {["", ...Object.keys(ICONS)].map(c => <button key={c} className={filters.cuisine === c ? "category active" : "category"} onClick={() => setFilters({ ...filters, cuisine: c })}>{ICONS[c] ?? "🍽️"} {c || "All"}</button>)}
//       <label className="category"><input type="checkbox" checked={filters.veg} onChange={set("veg")} /> Veg only</label>
//       <input className="category" type="number" min="0" placeholder="Max ₹" value={filters.max_price} onChange={set("max_price")} />
//       <input className="category" type="number" min="0" max="5" step="0.5" placeholder="Min ★" value={filters.min_rating} onChange={set("min_rating")} />
//       <input className="category" type="number" min="0" placeholder="Max min" value={filters.max_eta} onChange={set("max_eta")} />
//     </div>}
//     {error && <p className="form-error">{error}</p>}
//     {menu ? <>
//       <button className="secondary" onClick={() => setMenu(null)}>← All restaurants</button>
//       {!menu.open && <p className="form-error">This restaurant is closed right now.</p>}
//       <div className="food-grid">{menu.dishes.map(d => <DishCard key={d.dish_id} dish={d} sub={`★ ${d.rating}`} onAdd={onAdd} />)}</div>
//     </> : restaurants?.length ? restaurants.map(r => <div key={r.restaurant_id} className="restaurant">
//       <button className="restaurant-head" onClick={() => api.get(`/api/restaurants/${r.restaurant_id}/menu`).then(setMenu)}>
//         <b>{r.name}</b><span>★ {r.rating} · {r.distance_km} km · from {r.eta_min} min · Full menu →</span>
//       </button>
//       <div className="food-grid">{r.matching_dishes.map(d => <DishCard key={d.dish_id} dish={d} sub={`★ ${d.rating}`} onAdd={onAdd} />)}</div>
//     </div>) : restaurants && <div className="empty">Nothing matches. Try relaxing a filter.</div>}
//   </section>;
// }

// function Cart({ cart, onCart, onOrder, goMenu }) {
//   const [preview, setPreview] = useState(null);
//   const [agreed, setAgreed] = useState(false);
//   const [error, setError] = useState("");
//   const run = async fn => { setError(""); try { await fn(); } catch (e) { setError(e.message); } };
//   const change = (dish_id, quantity) => run(async () => { onCart(await api.post("/api/cart/items", { dish_id, quantity, mode: "set" })); setPreview(null); });

//   if (!cart?.items.length) return <section className="page-panel"><h2>Your <span>cart</span></h2>
//     <div className="empty-cart"><div>🛍️</div><h3>Your cart is waiting for something tasty</h3><button className="primary" onClick={goMenu}>Explore menu</button></div></section>;
//   return <section className="page-panel"><div className="eyebrow">{cart.restaurant_name}</div><h2>Your <span>cart</span></h2>
//     <div className="cart-layout">
//       <div className="cart-list">{cart.items.map(i => <div className="cart-line" key={i.dish_id}>
//         <div className="cart-desc"><b>{i.name}</b><small>₹{i.unit_price} each</small></div>
//         <div className="qty"><button onClick={() => change(i.dish_id, i.quantity - 1)}><Minus size={14} /></button><b>{i.quantity}</b><button onClick={() => change(i.dish_id, i.quantity + 1)}><Plus size={14} /></button></div>
//         <b>₹{i.line_total}</b><button className="remove" onClick={() => change(i.dish_id, 0)}><X size={17} /></button>
//       </div>)}</div>
//       <aside className="summary"><h3>Order summary</h3>
//         <div className="grand"><b>Total</b><strong>₹{cart.total}</strong></div>
//         <div><span>Arrives in</span><b>about {cart.eta_min} min</b></div>
//         {!preview ? <button className="primary full" onClick={() => run(async () => { setPreview(await api.post("/api/orders/preview")); setAgreed(false); })}>Review order <ArrowRight size={17} /></button> : <>
//           <p>Deliver to <b>{preview.address}</b></p>
//           {preview.needs_high_value_confirmation && <label className="agree"><input type="checkbox" checked={agreed} onChange={e => setAgreed(e.target.checked)} /> Yes, I really want to spend ₹{preview.total}</label>}
//           <button className="primary full" disabled={preview.needs_high_value_confirmation && !agreed} onClick={() => run(async () => {
//             const order = await api.post("/api/orders", { confirmation_id: preview.confirmation_id, confirm_high_value: agreed });
//             setPreview(null); onCart(await api.get("/api/cart")); onOrder(order);
//           })}>Confirm and place order</button>
//         </>}
//         {error && <p className="form-error">{error}</p>}
//         <small className="demo-note">Demo checkout only. No payment is collected.</small>
//       </aside>
//     </div></section>;
// }

// function Track({ order, onUpdate }) {
//   const [history, setHistory] = useState([]);
//   const [error, setError] = useState("");
//   useEffect(() => { api.get("/api/orders").then(setHistory).catch(() => {}); }, [order?.order_id, order?.status]);
//   const at = STEPS.indexOf(order?.status);
//   return <section className="page-panel"><div className="eyebrow">LIVE UPDATES</div><h2>Track your <span>order</span></h2>
//     {order ? <div className="track-card">
//       <div className="track-emoji">{order.status === "CANCELLED" ? "❌" : order.status === "DELIVERED" ? "🎉" : "🛵"}</div>
//       <h3>{order.restaurant_name}</h3><p>{order.order_id} · ₹{order.total} · {order.status.replaceAll("_", " ")}</p>
//       <div className="track-steps">{STEPS.map((s, i) => <div key={s} className={i <= at ? "step done" : "step"}><i>{i <= at ? "✓" : i + 1}</i><b>{s.replaceAll("_", " ").toLowerCase()}</b></div>)}</div>
//       {at >= 0 && at <= 1 && <button className="secondary" onClick={() => api.post(`/api/orders/${order.order_id}/cancel`).then(onUpdate).catch(e => setError(e.message))}>Cancel order</button>}
//       {error && <p className="form-error">{error}</p>}
//     </div> : <div className="track-card"><h3>No order selected</h3></div>}
//     {history.map(o => <button className="history" key={o.order_id} onClick={() => onUpdate(o)}>
//       <b>{o.restaurant_name}</b><span>{o.items.map(i => `${i.quantity}× ${i.name}`).join(", ")} · ₹{o.total} · {o.status}</span></button>)}
//   </section>;
// }

// function ProfilePage({ user, onSaved }) {
//   const [form, setForm] = useState({ ...user, allergens: user.allergens.join(", ") });
//   const [note, setNote] = useState("");
//   return <section className="page-panel auth-panel"><h2>Your <span>profile</span></h2>
//     <form className="checkout auth-card" onSubmit={e => { e.preventDefault(); api.put("/auth/profile", toProfile(form)).then(u => { onSaved(u); setNote("Saved. Your cart was cleared so new rules apply."); }).catch(err => setNote(err.message)); }}>
//       <ProfileFields form={form} update={k => e => setForm({ ...form, [k]: e.target.value })} />
//       <button className="primary full">Save</button>{note && <p>{note}</p>}
//     </form></section>;
// }

// function App() {
//   const [user, setUser] = useState(null);
//   const [page, setPage] = useState("home");
//   const [cart, setCart] = useState(null);
//   const [order, setOrder] = useState(null);
//   const [chatOpen, setChatOpen] = useState(() => window.innerWidth > 900);
//   const [mobileMenu, setMobileMenu] = useState(false);
//   const [notice, setNotice] = useState("");

//   const signedIn = useCallback(u => { setUser(u); api.get("/api/cart").then(setCart).catch(() => {}); }, []);
//   useEffect(() => {
//     if (session.get()) api.get("/auth/me").then(signedIn).catch(e => e.status === 401 && session.set(null));
//   }, [signedIn]);

//   // Live tracking pushed by the server.
//   useEffect(() => {
//     if (!order || ["DELIVERED", "CANCELLED"].includes(order.status)) return;
//     const controller = new AbortController();
//     sse(`/api/orders/${order.order_id}/events`, { signal: controller.signal, onEvent: setOrder }).catch(() => {});
//     return () => controller.abort();
//   }, [order?.order_id, order?.status === "CANCELLED"]);

//   const nav = p => { setPage(!user && ["cart", "track", "profile", "menu"].includes(p) ? "login" : p); setMobileMenu(false); window.scrollTo(0, 0); };
//   const logout = () => { api.post("/auth/logout").catch(() => {}); session.set(null); setUser(null); setCart(null); setOrder(null); setPage("home"); };
//   const add = async (dish, replace_cart = false) => {
//     setNotice("");
//     try { setCart(await api.post("/api/cart/items", { dish_id: dish.dish_id, quantity: 1, replace_cart })); setNotice(`Added ${dish.name}`); }
//     catch (e) {
//       if (e.message.includes("another restaurant") && window.confirm("Your cart has food from another restaurant. Start a new cart?")) return add(dish, true);
//       setNotice(e.message);
//     }
//   };
//   const placed = o => { setOrder(o); setPage("track"); };
//   const count = cart?.items.reduce((n, i) => n + i.quantity, 0) ?? 0;

//   return <div className="app">
//     <header className="topbar">
//       <a className="brand" onClick={() => nav("home")}><span className="brand-icon"><ChefHat size={27} /></span><span>Twiggy <b>Genie</b></span></a>
//       <button className="mobile-toggle" onClick={() => setMobileMenu(!mobileMenu)} aria-label="Menu"><MenuIcon /></button>
//       <nav className={mobileMenu ? "nav open" : "nav"}>
//         {[["home", "Home"], ["menu", "Menu"], ["track", "Track Order"], ...(user ? [["profile", "Profile"]] : [])].map(([p, label]) =>
//           <a key={p} className={page === p ? "active" : ""} onClick={() => nav(p)}>{label}</a>)}
//       </nav>
//       <div className="header-actions">
//         <button className="cart-button" onClick={() => nav("cart")} aria-label="Open cart"><ShoppingBag size={19} /><span>Cart</span>{count > 0 && <i>{count}</i>}</button>
//         {user ? <><span className="user-name">Hi, {user.name.split(" ")[0]}</span><button className="login-button" onClick={logout}>Logout</button></>
//           : <button className="login-button" onClick={() => nav("login")}>Login</button>}
//       </div>
//     </header>
//     <main>
//       {page === "home" && <>
//         <section className="hero">
//           <div className="hero-copy">
//             <div className="eyebrow"><Sparkles size={15} /> ORDER SMARTER WITH AI</div>
//             <h1>Your cravings.<br />Your Genie. <span>One chat.</span></h1>
//             <p>Order your favourite food from any AI assistant. Just ask, and Twiggy Genie takes care of the rest, powered by MCP.</p>
//             <div className="hero-buttons">
//               <button className="primary" onClick={() => (user ? setChatOpen(true) : nav("login"))}><MessageCircle size={18} /> Chat with Genie <ArrowRight size={17} /></button>
//               <button className="secondary" onClick={() => nav("menu")}><Utensils size={18} /> Explore menu</button>
//             </div>
//             <div className="trust-row"><span><ShieldCheck /> Allergy safe</span><span><Truck /> Fast delivery</span><span><Clock /> Live tracking</span></div>
//           </div>
//           <div className="hero-art">
//             <div className="hero-orbit orbit-one"></div><div className="hero-orbit orbit-two"></div><div className="hero-food">🍕</div>
//             <div className="genie-robot"><div className="robot-antenna"></div><div className="robot-head"><div className="robot-face"><i></i><i></i><b>⌣</b></div></div><div className="robot-body"><ChefHat size={39} /></div><div className="robot-arm"></div></div>
//           </div>
//         </section>
//         <div className="benefits">
//           <div><span className="benefit-icon purple"><Sparkles /></span><div><b>AI-powered</b><small>Chat to order</small></div></div>
//           <div><span className="benefit-icon orange"><Truck /></span><div><b>Honest ETA</b><small>Prep plus travel time</small></div></div>
//           <div><span className="benefit-icon green"><ShieldCheck /></span><div><b>You confirm</b><small>Nothing ordered without yes</small></div></div>
//           <div><span className="benefit-icon blue"><Utensils /></span><div><b>Any assistant</b><small>Works over MCP</small></div></div>
//         </div>
//       </>}
//       {page === "login" && !user && <Auth onSuccess={d => { session.set(d.token); signedIn(d); setPage("menu"); setChatOpen(window.innerWidth > 900); }} />}
//       {page === "menu" && user && <Browse key={user.diet + user.city} onAdd={add} />}
//       {page === "cart" && user && <Cart cart={cart} onCart={setCart} onOrder={placed} goMenu={() => nav("menu")} />}
//       {page === "track" && user && <Track order={order} onUpdate={setOrder} />}
//       {page === "profile" && user && <ProfilePage user={user} onSaved={u => { setUser(u); api.get("/api/cart").then(setCart); }} />}
//     </main>
//     {notice && <div className="toast" onClick={() => setNotice("")}>{notice}</div>}
//     <footer><a className="brand"><span className="brand-icon"><ChefHat size={22} /></span>Twiggy <b>Genie</b></a><p>Good food. Smart ordering. A little bit of magic. ✨</p><small>Demo project. No real restaurant, payment or delivery.</small></footer>
//     {user && (chatOpen
//       ? <Chat key={user.email} cart={cart} onCart={setCart} onOrder={o => setOrder(o)} onClose={() => setChatOpen(false)} orderUpdate={order} />
//       : <button className="chat-fab" onClick={() => setChatOpen(true)}><MessageCircle size={20} /> Ask Genie</button>)}
//   </div>;
// }

// createRoot(document.getElementById("root")).render(<App />);




// import React, { useCallback, useEffect, useState } from "react";
// import { createRoot } from "react-dom/client";
// import { ChefHat, Search, ShoppingBag, Plus, Minus, X, MessageCircle, Sparkles, Truck, ShieldCheck, Clock, Menu as MenuIcon, ArrowRight, Utensils } from "lucide-react";
// import Auth from "./Auth.jsx";
// import Chat from "./Chat.jsx";
// import ProfileFields, { toProfile } from "./ProfileFields.jsx";
// import { api, session, sse } from "./api.js";
// import "./style.css";

// const STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
// const ICONS = { "North Indian": "🍛", "South Indian": "🥞", Chinese: "🥡", Italian: "🍕", Biryani: "🍚", "Street Food": "🌮", Beverages: "🥤", Desserts: "🍰" };

// // Photo links from the earlier project. To add your own, put a file in frontend/public/dishes/,
// // named after the dish: "Masala Dosa" -> masala-dosa.jpg
// const PHOTOS = {
//   "margherita-pizza": "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=700",
//   "farmhouse-pizza": "https://images.unsplash.com/photo-1571407970349-bc81e7e96d47?w=700",
//   "cold-coffee": "https://images.unsplash.com/photo-1517701604599-bb29b565090c?w=700",
//   "chocolate-brownie": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=700",
// };

// function DishImage({ dish }) {
//   const slug = dish.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
//   const [failed, setFailed] = useState(false);
//   if (failed) return dish.diet === "nonveg" ? "🍗" : dish.diet === "egg" ? "🍳" : "🥗";
//   return <img src={PHOTOS[slug] ?? `/dishes/${slug}.jpg`} alt={dish.name} loading="lazy" onError={() => setFailed(true)} />;
// }

// function DishCard({ dish, sub, onAdd }) {
//   return <article className="food-card">
//     <div className="food-image emoji"><DishImage dish={dish} />
//       <span className="food-tag">{dish.diet}{dish.jain_friendly ? " · Jain" : ""}</span></div>
//     <div className="food-info">
//       <div className="food-title"><h3>{dish.name}</h3><b>₹{dish.price}</b></div>
//       <p>{sub} · {dish.eta_min} min {"🌶️".repeat(dish.spice_level)}</p>
//       <button className="add-button" onClick={() => onAdd(dish)}><Plus size={16} /> Add to cart</button>
//     </div>
//   </article>;
// }

// function Browse({ onAdd }) {
//   const [filters, setFilters] = useState({ q: "", cuisine: "", veg: false, max_price: "", min_rating: "", max_eta: "" });
//   const [restaurants, setRestaurants] = useState(null);
//   const [menu, setMenu] = useState(null);
//   const [error, setError] = useState("");
//   const set = key => e => setFilters({ ...filters, [key]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

//   useEffect(() => {
//     const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v !== "" && v !== false));
//     const timer = setTimeout(() => api.get(`/api/restaurants?${query}`).then(setRestaurants).catch(e => setError(e.message)), 250);
//     return () => clearTimeout(timer);
//   }, [filters]);

//   return <section className="menu-section">
//     <div className="section-heading">
//       <div><div className="eyebrow">SAFE FOR YOUR DIET AND ALLERGIES</div><h2>Explore <span>{menu ? menu.name : "restaurants"}</span></h2></div>
//       {!menu && <div className="searchbox"><Search size={18} /><input value={filters.q} onChange={set("q")} placeholder="Search dishes..." /></div>}
//     </div>
//     {!menu && <div className="category-row">
//       {["", ...Object.keys(ICONS)].map(c => <button key={c} className={filters.cuisine === c ? "category active" : "category"} onClick={() => setFilters({ ...filters, cuisine: c })}>{ICONS[c] ?? "🍽️"} {c || "All"}</button>)}
//       <label className="category"><input type="checkbox" checked={filters.veg} onChange={set("veg")} /> Veg only</label>
//       <input className="category" type="number" min="0" placeholder="Max ₹" value={filters.max_price} onChange={set("max_price")} />
//       <input className="category" type="number" min="0" max="5" step="0.5" placeholder="Min ★" value={filters.min_rating} onChange={set("min_rating")} />
//       <input className="category" type="number" min="0" title="Maximum delivery time in minutes" aria-label="Maximum delivery time in minutes" placeholder="Max min" value={filters.max_eta} onChange={set("max_eta")} />
//     </div>}
//     {error && <p className="form-error">{error}</p>}
//     {menu ? <>
//       <button className="secondary" onClick={() => setMenu(null)}>← All restaurants</button>
//       {!menu.open && <p className="form-error">This restaurant is closed right now.</p>}
//       <div className="food-grid">{menu.dishes.map(d => <DishCard key={d.dish_id} dish={d} sub={`★ ${d.rating}`} onAdd={onAdd} />)}</div>
//     </> : restaurants?.length ? restaurants.map(r => <div key={r.restaurant_id} className="restaurant">
//       <button className="restaurant-head" onClick={() => api.get(`/api/restaurants/${r.restaurant_id}/menu`).then(setMenu)}>
//         <b>{r.name}</b><span>★ {r.rating} · {r.distance_km} km · from {r.eta_min} min · Full menu →</span>
//       </button>
//       <div className="food-grid">{r.matching_dishes.map(d => <DishCard key={d.dish_id} dish={d} sub={`★ ${d.rating}`} onAdd={onAdd} />)}</div>
//     </div>) : restaurants && <div className="empty">Nothing matches. Try relaxing a filter.</div>}
//   </section>;
// }

// function Cart({ cart, onCart, onOrder, goMenu }) {
//   const [preview, setPreview] = useState(null);
//   const [agreed, setAgreed] = useState(false);
//   const [error, setError] = useState("");
//   const run = async fn => { setError(""); try { await fn(); } catch (e) { setError(e.message); } };
//   const change = (dish_id, quantity) => run(async () => { onCart(await api.post("/api/cart/items", { dish_id, quantity, mode: "set" })); setPreview(null); });

//   if (!cart?.items.length) return <section className="page-panel"><h2>Your <span>cart</span></h2>
//     <div className="empty-cart"><div>🛍️</div><h3>Your cart is waiting for something tasty</h3><button className="primary" onClick={goMenu}>Explore menu</button></div></section>;
//   return <section className="page-panel"><div className="eyebrow">{cart.restaurant_name}</div><h2>Your <span>cart</span></h2>
//     <div className="cart-layout">
//       <div className="cart-list">{cart.items.map(i => <div className="cart-line" key={i.dish_id}>
//         <div className="cart-desc"><b>{i.name}</b><small>₹{i.unit_price} each</small></div>
//         <div className="qty"><button onClick={() => change(i.dish_id, i.quantity - 1)}><Minus size={14} /></button><b>{i.quantity}</b><button onClick={() => change(i.dish_id, i.quantity + 1)}><Plus size={14} /></button></div>
//         <b>₹{i.line_total}</b><button className="remove" onClick={() => change(i.dish_id, 0)}><X size={17} /></button>
//       </div>)}</div>
//       <aside className="summary"><h3>Order summary</h3>
//         <div className="grand"><b>Total</b><strong>₹{cart.total}</strong></div>
//         <div><span>Arrives in</span><b>about {cart.eta_min} min</b></div>
//         {!preview ? <button className="primary full" onClick={() => run(async () => { setPreview(await api.post("/api/orders/preview")); setAgreed(false); })}>Review order <ArrowRight size={17} /></button> : <>
//           <p>Deliver to <b>{preview.address}</b></p>
//           {preview.needs_high_value_confirmation && <label className="agree"><input type="checkbox" checked={agreed} onChange={e => setAgreed(e.target.checked)} /> Yes, I really want to spend ₹{preview.total}</label>}
//           <button className="primary full" disabled={preview.needs_high_value_confirmation && !agreed} onClick={() => run(async () => {
//             const order = await api.post("/api/orders", { confirmation_id: preview.confirmation_id, confirm_high_value: agreed });
//             setPreview(null); onCart(await api.get("/api/cart")); onOrder(order);
//           })}>Confirm and place order</button>
//         </>}
//         {error && <p className="form-error">{error}</p>}
//         <small className="demo-note">Demo checkout only. No payment is collected.</small>
//       </aside>
//     </div></section>;
// }

// function Track({ order, onUpdate }) {
//   const [history, setHistory] = useState([]);
//   const [error, setError] = useState("");
//   useEffect(() => { api.get("/api/orders").then(setHistory).catch(() => { }); }, [order?.order_id, order?.status]);
//   const at = STEPS.indexOf(order?.status);
//   return <section className="page-panel"><div className="eyebrow">LIVE UPDATES</div><h2>Track your <span>order</span></h2>
//     {order ? <div className="track-card">
//       <div className="track-emoji">{order.status === "CANCELLED" ? "❌" : order.status === "DELIVERED" ? "🎉" : "🛵"}</div>
//       <h3>{order.restaurant_name}</h3><p>{order.order_id} · ₹{order.total} · {order.status.replaceAll("_", " ")}</p>
//       <div className="track-steps">{STEPS.map((s, i) => <div key={s} className={i <= at ? "step done" : "step"}><i>{i <= at ? "✓" : i + 1}</i><b>{s.replaceAll("_", " ").toLowerCase()}</b></div>)}</div>
//       {at >= 0 && at <= 1 && <button className="secondary" onClick={() => api.post(`/api/orders/${order.order_id}/cancel`).then(onUpdate).catch(e => setError(e.message))}>Cancel order</button>}
//       {error && <p className="form-error">{error}</p>}
//     </div> : <div className="track-card"><h3>No order selected</h3></div>}
//     {history.map(o => <button className="history" key={o.order_id} onClick={() => onUpdate(o)}>
//       <b>{o.restaurant_name}</b><span>{o.items.map(i => `${i.quantity}× ${i.name}`).join(", ")} · ₹{o.total} · {o.status}</span></button>)}
//   </section>;
// }

// function ProfilePage({ user, onSaved }) {
//   const [form, setForm] = useState({ ...user, allergens: user.allergens.join(", ") });
//   const [note, setNote] = useState("");
//   return <section className="page-panel auth-panel"><h2>Your <span>profile</span></h2>
//     <form className="checkout auth-card" onSubmit={e => { e.preventDefault(); api.put("/auth/profile", toProfile(form)).then(u => { onSaved(u); setNote("Saved. Your cart was cleared so new rules apply."); }).catch(err => setNote(err.message)); }}>
//       <ProfileFields form={form} update={k => e => setForm({ ...form, [k]: e.target.value })} />
//       <button className="primary full">Save</button>{note && <p>{note}</p>}
//     </form></section>;
// }

// function App() {
//   const [user, setUser] = useState(null);
//   const [page, setPage] = useState("home");
//   const [cart, setCart] = useState(null);
//   const [order, setOrder] = useState(null);
//   const [chatOpen, setChatOpen] = useState(() => window.innerWidth > 900);
//   const [mobileMenu, setMobileMenu] = useState(false);
//   const [notice, setNotice] = useState("");

//   const signedIn = useCallback(u => { setUser(u); api.get("/api/cart").then(setCart).catch(() => { }); }, []);
//   useEffect(() => {
//     if (session.get()) api.get("/auth/me").then(signedIn).catch(e => e.status === 401 && session.set(null));
//   }, [signedIn]);

//   // Live tracking pushed by the server.
//   useEffect(() => {
//     if (!order || ["DELIVERED", "CANCELLED"].includes(order.status)) return;
//     const controller = new AbortController();
//     sse(`/api/orders/${order.order_id}/events`, { signal: controller.signal, onEvent: setOrder }).catch(() => { });
//     return () => controller.abort();
//   }, [order?.order_id, order?.status === "CANCELLED"]);

//   const nav = p => { setPage(!user && ["cart", "track", "profile", "menu"].includes(p) ? "login" : p); setMobileMenu(false); window.scrollTo(0, 0); };
//   const logout = () => { api.post("/auth/logout").catch(() => { }); session.set(null); setUser(null); setCart(null); setOrder(null); setPage("home"); };
//   const add = async (dish, replace_cart = false) => {
//     setNotice("");
//     try { setCart(await api.post("/api/cart/items", { dish_id: dish.dish_id, quantity: 1, replace_cart })); setNotice(`Added ${dish.name}`); }
//     catch (e) {
//       if (e.message.includes("another restaurant") && window.confirm("Your cart has food from another restaurant. Start a new cart?")) return add(dish, true);
//       setNotice(e.message);
//     }
//   };
//   const placed = o => { setOrder(o); setPage("track"); };
//   const count = cart?.items.reduce((n, i) => n + i.quantity, 0) ?? 0;

//   return <div className="app">
//     <header className="topbar">
//       <a className="brand" onClick={() => nav("home")}><span className="brand-icon"><ChefHat size={27} /></span><span>Twiggy <b>Genie</b></span></a>
//       <button className="mobile-toggle" onClick={() => setMobileMenu(!mobileMenu)} aria-label="Menu"><MenuIcon /></button>
//       <nav className={mobileMenu ? "nav open" : "nav"}>
//         {[["home", "Home"], ["menu", "Menu"], ["track", "Track Order"], ...(user ? [["profile", "Profile"]] : [])].map(([p, label]) =>
//           <a key={p} className={page === p ? "active" : ""} onClick={() => nav(p)}>{label}</a>)}
//       </nav>
//       <div className="header-actions">
//         <button className="cart-button" onClick={() => nav("cart")} aria-label="Open cart"><ShoppingBag size={19} /><span>Cart</span>{count > 0 && <i>{count}</i>}</button>
//         {user ? <><span className="user-name">Hi, {user.name.split(" ")[0]}</span><button className="login-button" onClick={logout}>Logout</button></>
//           : <button className="login-button" onClick={() => nav("login")}>Login</button>}
//       </div>
//     </header>
//     <main>
//       {page === "home" && <>
//         <section className="hero">
//           <div className="hero-copy">
//             <div className="eyebrow"><Sparkles size={15} /> ORDER SMARTER WITH AI</div>
//             <h1>Your cravings.<br />Your Genie. <span>One chat.</span></h1>
//             <p>Order your favourite food from any AI assistant. Just ask, and Twiggy Genie takes care of the rest, powered by MCP.</p>
//             <div className="hero-buttons">
//               <button className="primary" onClick={() => (user ? setChatOpen(true) : nav("login"))}><MessageCircle size={18} /> Chat with Genie <ArrowRight size={17} /></button>
//               <button className="secondary" onClick={() => nav("menu")}><Utensils size={18} /> Explore menu</button>
//             </div>
//             <div className="trust-row"><span><ShieldCheck /> Allergy safe</span><span><Truck /> Fast delivery</span><span><Clock /> Live tracking</span></div>
//           </div>
//           <div className="hero-art">
//             <div className="hero-orbit orbit-one"></div><div className="hero-orbit orbit-two"></div><div className="hero-food">🍕</div>
//             <div className="genie-robot"><div className="robot-antenna"></div><div className="robot-head"><div className="robot-face"><i></i><i></i><b>⌣</b></div></div><div className="robot-body"><ChefHat size={39} /></div><div className="robot-arm"></div></div>
//           </div>
//         </section>
//         <div className="benefits">
//           <div><span className="benefit-icon purple"><Sparkles /></span><div><b>AI-powered</b><small>Chat to order</small></div></div>
//           <div><span className="benefit-icon orange"><Truck /></span><div><b>Honest ETA</b><small>Prep plus travel time</small></div></div>
//           <div><span className="benefit-icon green"><ShieldCheck /></span><div><b>You confirm</b><small>Nothing ordered without yes</small></div></div>
//           <div><span className="benefit-icon blue"><Utensils /></span><div><b>Any assistant</b><small>Works over MCP</small></div></div>
//         </div>
//       </>}
//       {page === "login" && !user && <Auth onSuccess={d => { session.set(d.token); signedIn(d); setPage("menu"); setChatOpen(window.innerWidth > 900); }} />}
//       {page === "menu" && user && <Browse key={user.diet + user.city} onAdd={add} />}
//       {page === "cart" && user && <Cart cart={cart} onCart={setCart} onOrder={placed} goMenu={() => nav("menu")} />}
//       {page === "track" && user && <Track order={order} onUpdate={setOrder} />}
//       {page === "profile" && user && <ProfilePage user={user} onSaved={u => { setUser(u); api.get("/api/cart").then(setCart); }} />}
//     </main>
//     {notice && <div className="toast" onClick={() => setNotice("")}>{notice}</div>}
//     <footer><a className="brand"><span className="brand-icon"><ChefHat size={22} /></span>Twiggy <b>Genie</b></a><p>Good food. Smart ordering. A little bit of magic. ✨</p><small>Demo project. No real restaurant, payment or delivery.</small></footer>
//     {user && (chatOpen
//       ? <Chat key={user.email} cart={cart} onCart={setCart} onOrder={o => setOrder(o)} onClose={() => setChatOpen(false)} orderUpdate={order} />
//       : <button className="chat-fab" onClick={() => setChatOpen(true)}><MessageCircle size={20} /> Ask Genie</button>)}
//   </div>;
// }

// createRoot(document.getElementById("root")).render(<App />);




import React, { useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { ChefHat, Search, ShoppingBag, Plus, Minus, X, MessageCircle, Sparkles, Truck, ShieldCheck, Clock, Menu as MenuIcon, ArrowRight, Utensils } from "lucide-react";
import Auth from "./Auth.jsx";
import Chat from "./Chat.jsx";
import ProfileFields, { toProfile } from "./ProfileFields.jsx";
import { api, session, sse } from "./api.js";
import "./style.css";

const STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
const ICONS = { "North Indian": "🍛", "South Indian": "🥞", Chinese: "🥡", Italian: "🍕", Biryani: "🍚", "Street Food": "🌮", Beverages: "🥤", Desserts: "🍰" };

// Photo links from the earlier project. To add your own, put a file in frontend/public/dishes/,
// named after the dish: "Masala Dosa" -> masala-dosa.jpg
const PHOTOS = {
  "margherita-pizza": "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=700",
  "farmhouse-pizza": "https://images.unsplash.com/photo-1571407970349-bc81e7e96d47?w=700",
  "cold-coffee": "https://images.unsplash.com/photo-1517701604599-bb29b565090c?w=700",
  "chocolate-brownie": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=700",
};

function DishImage({ dish }) {
  const slug = dish.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const [failed, setFailed] = useState(false);
  if (failed) return dish.diet === "nonveg" ? "🍗" : dish.diet === "egg" ? "🍳" : "🥗";
  return <img src={PHOTOS[slug] ?? `/dishes/${slug}.jpg`} alt={dish.name} loading="lazy" onError={() => setFailed(true)} />;
}

function DishCard({ dish, sub, onAdd }) {
  return <article className="food-card">
    <div className="food-image emoji"><DishImage dish={dish} />
      <span className="food-tag">{dish.diet}{dish.jain_friendly ? " · Jain" : ""}</span></div>
    <div className="food-info">
      <div className="food-title"><h3>{dish.name}</h3><b>₹{dish.price}</b></div>
      <p>{sub} · {dish.eta_min} min {"🌶️".repeat(dish.spice_level)}</p>
      <button className="add-button" onClick={() => onAdd(dish)}><Plus size={16} /> Add to cart</button>
    </div>
  </article>;
}

function Browse({ onAdd }) {
  const [filters, setFilters] = useState({ q: "", cuisine: "", veg: false, max_price: "", min_rating: "", max_eta: "" });
  const [restaurants, setRestaurants] = useState(null);
  const [menu, setMenu] = useState(null);
  const [error, setError] = useState("");
  const set = key => e => setFilters({ ...filters, [key]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  useEffect(() => {
    const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v !== "" && v !== false));
    const timer = setTimeout(() => api.get(`/api/restaurants?${query}`).then(setRestaurants).catch(e => setError(e.message)), 250);
    return () => clearTimeout(timer);
  }, [filters]);

  return <section className="menu-section">
    <div className="section-heading">
      <div><div className="eyebrow">SAFE FOR YOUR DIET AND ALLERGIES</div><h2>Explore <span>{menu ? menu.name : "restaurants"}</span></h2></div>
      {!menu && <div className="searchbox"><Search size={18} /><input value={filters.q} onChange={set("q")} placeholder="Search dishes..." /></div>}
    </div>
    {!menu && <div className="category-row">
      {["", ...Object.keys(ICONS)].map(c => <button key={c} className={filters.cuisine === c ? "category active" : "category"} onClick={() => setFilters({ ...filters, cuisine: c })}>{ICONS[c] ?? "🍽️"} {c || "All"}</button>)}
      <label className="category"><input type="checkbox" checked={filters.veg} onChange={set("veg")} /> Veg only</label>
      <input className="category" type="number" min="0" placeholder="Max ₹" value={filters.max_price} onChange={set("max_price")} />
      <input className="category" type="number" min="0" max="5" step="0.5" placeholder="Min ★" value={filters.min_rating} onChange={set("min_rating")} />
      <input className="category" type="number" min="0" title="Maximum delivery time in minutes" aria-label="Maximum delivery time in minutes" placeholder="Max min" value={filters.max_eta} onChange={set("max_eta")} />
    </div>}
    {error && <p className="form-error">{error}</p>}
    {menu ? <>
      <button className="secondary" onClick={() => setMenu(null)}>← All restaurants</button>
      {!menu.open && <p className="form-error">This restaurant is closed right now.</p>}
      <div className="food-grid">{menu.dishes.map(d => <DishCard key={d.dish_id} dish={d} sub={`★ ${d.rating}`} onAdd={onAdd} />)}</div>
    </> : restaurants?.length ? restaurants.map(r => <div key={r.restaurant_id} className="restaurant">
      <button className="restaurant-head" onClick={() => api.get(`/api/restaurants/${r.restaurant_id}/menu`).then(setMenu)}>
        <b>{r.name}</b><span>★ {r.rating} · {r.distance_km} km · from {r.eta_min} min · Full menu →</span>
      </button>
      <div className="food-grid">{r.matching_dishes.map(d => <DishCard key={d.dish_id} dish={d} sub={`★ ${d.rating}`} onAdd={onAdd} />)}</div>
    </div>) : restaurants && <div className="empty">Nothing matches. Try relaxing a filter.</div>}
  </section>;
}

function Cart({ cart, onCart, onOrder, goMenu }) {
  const [preview, setPreview] = useState(null);
  const [agreed, setAgreed] = useState(false);
  const [error, setError] = useState("");
  const run = async fn => {
    setError("");
    try { await fn(); } catch (e) {
      setPreview(null); // go back to "Review order" so a fresh confirmation id is made
      setError(/confirmation|cart changed/i.test(e.message) ? "This review is out of date. Click Review order again." : e.message);
    }
  };
  const change = (dish_id, quantity) => run(async () => { onCart(await api.post("/api/cart/items", { dish_id, quantity, mode: "set" })); setPreview(null); });

  if (!cart?.items.length) return <section className="page-panel"><h2>Your <span>cart</span></h2>
    <div className="empty-cart"><div>🛍️</div><h3>Your cart is waiting for something tasty</h3><button className="primary" onClick={goMenu}>Explore menu</button></div></section>;
  return <section className="page-panel"><div className="eyebrow">{cart.restaurant_name}</div><h2>Your <span>cart</span></h2>
    <div className="cart-layout">
      <div className="cart-list">{cart.items.map(i => <div className="cart-line" key={i.dish_id}>
        <div className="cart-desc"><b>{i.name}</b><small>₹{i.unit_price} each</small></div>
        <div className="qty"><button onClick={() => change(i.dish_id, i.quantity - 1)}><Minus size={14} /></button><b>{i.quantity}</b><button onClick={() => change(i.dish_id, i.quantity + 1)}><Plus size={14} /></button></div>
        <b>₹{i.line_total}</b><button className="remove" onClick={() => change(i.dish_id, 0)}><X size={17} /></button>
      </div>)}</div>
      <aside className="summary"><h3>Order summary</h3>
        <div className="grand"><b>Total</b><strong>₹{cart.total}</strong></div>
        <div><span>Arrives in</span><b>about {cart.eta_min} min</b></div>
        {!preview ? <button className="primary full" onClick={() => run(async () => { setPreview(await api.post("/api/orders/preview")); setAgreed(false); })}>Review order <ArrowRight size={17} /></button> : <>
          <p>Deliver to <b>{preview.address}</b></p>
          {preview.needs_high_value_confirmation && <label className="agree"><input type="checkbox" checked={agreed} onChange={e => setAgreed(e.target.checked)} /> Yes, I really want to spend ₹{preview.total}</label>}
          <button className="primary full" disabled={preview.needs_high_value_confirmation && !agreed} onClick={() => run(async () => {
            const order = await api.post("/api/orders", { confirmation_id: preview.confirmation_id, confirm_high_value: agreed });
            setPreview(null); onCart(await api.get("/api/cart")); onOrder(order);
          })}>Confirm and place order</button>
        </>}
        {error && <p className="form-error">{error}</p>}
        <small className="demo-note">Demo checkout only. No payment is collected.</small>
      </aside>
    </div></section>;
}

function Track({ order, onUpdate }) {
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => { api.get("/api/orders").then(setHistory).catch(() => { }); }, [order?.order_id, order?.status]);
  const at = STEPS.indexOf(order?.status);
  return <section className="page-panel"><div className="eyebrow">LIVE UPDATES</div><h2>Track your <span>order</span></h2>
    {order ? <div className="track-card">
      <div className="track-emoji">{order.status === "CANCELLED" ? "❌" : order.status === "DELIVERED" ? "🎉" : "🛵"}</div>
      <h3>{order.restaurant_name}</h3><p>{order.order_id} · ₹{order.total} · {order.status.replaceAll("_", " ")}</p>
      <div className="track-steps">{STEPS.map((s, i) => <div key={s} className={i <= at ? "step done" : "step"}><i>{i <= at ? "✓" : i + 1}</i><b>{s.replaceAll("_", " ").toLowerCase()}</b></div>)}</div>
      {at >= 0 && at <= 1 && <button className="secondary" onClick={() => api.post(`/api/orders/${order.order_id}/cancel`).then(onUpdate).catch(e => setError(e.message))}>Cancel order</button>}
      {error && <p className="form-error">{error}</p>}
    </div> : <div className="track-card"><h3>No order selected</h3></div>}
    {history.map(o => <button className="history" key={o.order_id} onClick={() => onUpdate(o)}>
      <b>{o.restaurant_name}</b><span>{o.items.map(i => `${i.quantity}× ${i.name}`).join(", ")} · ₹{o.total} · {o.status}</span></button>)}
  </section>;
}

function ProfilePage({ user, onSaved }) {
  const [form, setForm] = useState({ ...user, allergens: user.allergens.join(", ") });
  const [note, setNote] = useState("");
  return <section className="page-panel auth-panel"><h2>Your <span>profile</span></h2>
    <form className="checkout auth-card" onSubmit={e => { e.preventDefault(); api.put("/auth/profile", toProfile(form)).then(u => { onSaved(u); setNote("Saved. Your cart was cleared so new rules apply."); }).catch(err => setNote(err.message)); }}>
      <ProfileFields form={form} update={k => e => setForm({ ...form, [k]: e.target.value })} />
      <button className="primary full">Save</button>{note && <p>{note}</p>}
    </form></section>;
}

function App() {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState("home");
  const [cart, setCart] = useState(null);
  const [order, setOrder] = useState(null);
  const [chatOpen, setChatOpen] = useState(() => window.innerWidth > 900);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [notice, setNotice] = useState("");

  const signedIn = useCallback(u => { setUser(u); api.get("/api/cart").then(setCart).catch(() => { }); }, []);
  useEffect(() => {
    if (session.get()) api.get("/auth/me").then(signedIn).catch(e => e.status === 401 && session.set(null));
  }, [signedIn]);

  // Live tracking pushed by the server.
  useEffect(() => {
    if (!order || ["DELIVERED", "CANCELLED"].includes(order.status)) return;
    const controller = new AbortController();
    sse(`/api/orders/${order.order_id}/events`, { signal: controller.signal, onEvent: setOrder }).catch(() => { });
    return () => controller.abort();
  }, [order?.order_id, order?.status === "CANCELLED"]);

  const nav = p => { setPage(!user && ["cart", "track", "profile", "menu"].includes(p) ? "login" : p); setMobileMenu(false); window.scrollTo(0, 0); };
  const logout = () => { api.post("/auth/logout").catch(() => { }); session.set(null); setUser(null); setCart(null); setOrder(null); setPage("home"); };
  const add = async (dish, replace_cart = false) => {
    setNotice("");
    try { setCart(await api.post("/api/cart/items", { dish_id: dish.dish_id, quantity: 1, replace_cart })); setNotice(`Added ${dish.name}`); }
    catch (e) {
      if (e.message.includes("another restaurant") && window.confirm("Your cart has food from another restaurant. Start a new cart?")) return add(dish, true);
      setNotice(e.message);
    }
  };
  const placed = o => { setOrder(o); setPage("track"); };
  const count = cart?.items.reduce((n, i) => n + i.quantity, 0) ?? 0;

  return <div className="app">
    <header className="topbar">
      <a className="brand" onClick={() => nav("home")}><span className="brand-icon"><ChefHat size={27} /></span><span>Twiggy <b>Genie</b></span></a>
      <button className="mobile-toggle" onClick={() => setMobileMenu(!mobileMenu)} aria-label="Menu"><MenuIcon /></button>
      <nav className={mobileMenu ? "nav open" : "nav"}>
        {[["home", "Home"], ["menu", "Menu"], ["track", "Track Order"], ...(user ? [["profile", "Profile"]] : [])].map(([p, label]) =>
          <a key={p} className={page === p ? "active" : ""} onClick={() => nav(p)}>{label}</a>)}
      </nav>
      <div className="header-actions">
        <button className="cart-button" onClick={() => nav("cart")} aria-label="Open cart"><ShoppingBag size={19} /><span>Cart</span>{count > 0 && <i>{count}</i>}</button>
        {user ? <><span className="user-name">Hi, {user.name.split(" ")[0]}</span><button className="login-button" onClick={logout}>Logout</button></>
          : <button className="login-button" onClick={() => nav("login")}>Login</button>}
      </div>
    </header>
    <main>
      {page === "home" && <>
        <section className="hero">
          <div className="hero-copy">
            <div className="eyebrow"><Sparkles size={15} /> ORDER SMARTER WITH AI</div>
            <h1>Your cravings.<br />Your Genie. <span>One chat.</span></h1>
            <p>Order your favourite food from any AI assistant. Just ask, and Twiggy Genie takes care of the rest, powered by MCP.</p>
            <div className="hero-buttons">
              <button className="primary" onClick={() => (user ? setChatOpen(true) : nav("login"))}><MessageCircle size={18} /> Chat with Genie <ArrowRight size={17} /></button>
              <button className="secondary" onClick={() => nav("menu")}><Utensils size={18} /> Explore menu</button>
            </div>
            <div className="trust-row"><span><ShieldCheck /> Allergy safe</span><span><Truck /> Fast delivery</span><span><Clock /> Live tracking</span></div>
          </div>
          <div className="hero-art">
            <div className="hero-orbit orbit-one"></div><div className="hero-orbit orbit-two"></div><div className="hero-food">🍕</div>
            <div className="genie-robot"><div className="robot-antenna"></div><div className="robot-head"><div className="robot-face"><i></i><i></i><b>⌣</b></div></div><div className="robot-body"><ChefHat size={39} /></div><div className="robot-arm"></div></div>
          </div>
        </section>
        <div className="benefits">
          <div><span className="benefit-icon purple"><Sparkles /></span><div><b>AI-powered</b><small>Chat to order</small></div></div>
          <div><span className="benefit-icon orange"><Truck /></span><div><b>Honest ETA</b><small>Prep plus travel time</small></div></div>
          <div><span className="benefit-icon green"><ShieldCheck /></span><div><b>You confirm</b><small>Nothing ordered without yes</small></div></div>
          <div><span className="benefit-icon blue"><Utensils /></span><div><b>Any assistant</b><small>Works over MCP</small></div></div>
        </div>
      </>}
      {page === "login" && !user && <Auth onSuccess={d => { session.set(d.token); signedIn(d); setPage("menu"); setChatOpen(window.innerWidth > 900); }} />}
      {page === "menu" && user && <Browse key={user.diet + user.city} onAdd={add} />}
      {page === "cart" && user && <Cart cart={cart} onCart={setCart} onOrder={placed} goMenu={() => nav("menu")} />}
      {page === "track" && user && <Track order={order} onUpdate={setOrder} />}
      {page === "profile" && user && <ProfilePage user={user} onSaved={u => { setUser(u); api.get("/api/cart").then(setCart); }} />}
    </main>
    {notice && <div className="toast" onClick={() => setNotice("")}>{notice}</div>}
    <footer><a className="brand"><span className="brand-icon"><ChefHat size={22} /></span>Twiggy <b>Genie</b></a><p>Good food. Smart ordering. A little bit of magic. ✨</p><small>Demo project. No real restaurant, payment or delivery.</small></footer>
    {user && (chatOpen
      ? <Chat key={user.email} cart={cart} onCart={setCart} onOrder={o => setOrder(o)} onClose={() => setChatOpen(false)} orderUpdate={order} />
      : <button className="chat-fab" onClick={() => setChatOpen(true)}><MessageCircle size={20} /> Ask Genie</button>)}
  </div>;
}

createRoot(document.getElementById("root")).render(<App />);