import React from "react";

export const emptyProfile = { address: "", city: "Bengaluru", diet: "nonveg", allergens: "", budget: 500 };
export const toProfile = f => ({
  address: f.address, city: f.city, diet: f.diet, budget: Number(f.budget) || 500,
  lat: f.lat ?? null, lng: f.lng ?? null,
  allergens: String(f.allergens).split(",").map(s => s.trim()).filter(Boolean),
});
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune", "Chennai"];

export default function ProfileFields({ form, update }) {
  return <>
    <input placeholder="Delivery address" aria-label="Delivery address" value={form.address} onChange={update("address")} />
    <input list="cities" required placeholder="City" aria-label="City" value={form.city} onChange={update("city")} />
    <datalist id="cities">{CITIES.map(c => <option key={c} value={c} />)}</datalist>
    <label>Diet<select value={form.diet} onChange={update("diet")}>
      <option value="veg">Vegetarian</option><option value="jain">Jain</option>
      <option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option>
    </select></label>
    <input placeholder="Allergens, comma separated (peanut, dairy)" aria-label="Allergens" value={form.allergens} onChange={update("allergens")} />
    <label>Default budget (₹)<input type="number" min="1" required value={form.budget} onChange={update("budget")} /></label>
  </>;
}
