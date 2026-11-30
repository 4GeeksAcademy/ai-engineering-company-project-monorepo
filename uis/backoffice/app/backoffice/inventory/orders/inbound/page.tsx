"use client";

import { IngredientOptions, LocationOptions } from "../OrderOptions";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  fetchIngredients,
  createInboundOrder,
  captureInboundOrder,
  type Ingredient,
} from "../../../../../lib/inventory";

import { track } from "../../../../../lib/telemetry";

export default function InboundPage() {
  const router = useRouter();
  const trackedFormVisit = useRef(false);

  const [authenticated, setAuthenticated] = useState(false);
  const [products, setProducts] = useState<Ingredient[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [ingredientId, setIngredientId] = useState("");
  const [quantity, setQuantity] = useState("");
  const [supplier, setSupplier] = useState("");
  const [unitCost, setUnitCost] = useState("");
  const [locationId, setLocationId] = useState("1");

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    const token = localStorage.getItem("brasaland_token");

    if (!token) {
      router.replace("/login");
      return;
    }

    if (!trackedFormVisit.current) {
      trackedFormVisit.current = true;
      track("inbound_order_form_started", {
        form_route: "/backoffice/inventory/orders/inbound",
        source: new URLSearchParams(
          window.location.search
        ).has("ingredient_id") ? "inventory" : "deep_link",
      });
    }

    const params = new URLSearchParams(window.location.search);
    const selectedId = params.get("ingredient_id");

    fetchIngredients()
      .then((data) => {
        setProducts(data);

        if (selectedId && data.some(
          (item) => String(item.id) === selectedId
        )) {
          setIngredientId(selectedId);
        }
      })
      .catch((err) => {
        setError(err instanceof Error
          ? err.message
          : "No se pudieron cargar los ingredientes.");
      })
      .finally(() => {
        setAuthenticated(true);
        setLoading(false);
      });
  }, [router]);

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setSuccess("");

    const amount = Number(quantity);
    const location = Number(locationId);

    if (!ingredientId || !Number.isFinite(amount) || amount <= 0) {
      setError("Selecciona un ingrediente y una cantidad válida.");
      return;
    }

    if (!Number.isInteger(location) || location < 1 || location > 14) {
      setError("Selecciona un local válido del 1 al 14.");
      return;
    }

    const price = unitCost.trim() === ""
      ? undefined
      : Number(unitCost);

    if (price !== undefined && (!Number.isFinite(price) || price <= 0)) {
      setError("Introduce un precio unitario válido.");
      return;
    }

    setSaving(true);

    try {
      const created = await createInboundOrder({
        ingredient_id: Number(ingredientId),
        quantity: amount,
        supplier_name: supplier.trim(),
        unit_cost: price,
        location_id: location,
      });

      const product = products.find(
        p => p.id === Number(ingredientId)
      );

      if (product) {
        captureInboundOrder(product, {
          ingredient_id: product.id, quantity: amount, supplier_name: supplier.trim(),
          location_id: location, unit_cost: price,
        }, created);
      }

      setSuccess("Entrega registrada correctamente.");

      setIngredientId("");
      setQuantity("");
      setSupplier("");
      setUnitCost("");
      setLocationId("1");
    } catch (err) {
      setError(err instanceof Error
        ? err.message
        : "No se pudo registrar la entrega.");
    } finally {
      setSaving(false);
    }
  }

  if (!authenticated) {
    return <main>Comprobando acceso...</main>;
  }

  const fieldStyle = {
    padding: 12,
    border: "1px solid #ccc",
    borderRadius: 8,
    width: "100%",
    boxSizing: "border-box" as const,
  };

  const labelStyle = {
    display: "grid",
    gap: 6,
  };

  return (
    <main style={{
      maxWidth: 650,
      margin: "45px auto",
      padding: 24,
    }}>
      <p>Brasaland · Operaciones</p>

      <h1>Registrar entrada de ingredientes</h1>

      <p>
        Registra las entregas recibidas de proveedores
        en los restaurantes de Brasaland.
      </p>

      <nav style={{ marginBottom: 25 }}>
        <Link href="/backoffice/inventory/products">
          Volver al inventario
        </Link>
      </nav>

      {loading && <p>Cargando ingredientes...</p>}

      {error && (
        <p role="alert" style={{
          background: "#fff0ed",
          padding: 14,
          color: "#a22020",
          borderRadius: 8,
        }}>
          {error}
        </p>
      )}

      {success && (
        <p role="status" style={{
          background: "#e7f7ea",
          padding: 14,
          color: "#176c31",
          borderRadius: 8,
        }}>
          {success}
        </p>
      )}

      {!loading && (
        <form onSubmit={handleSubmit} style={{
          display: "grid",
          gap: 20,
          marginTop: 24,
        }}>
          <label style={labelStyle}>
            Ingrediente
            <select
              style={fieldStyle}
              value={ingredientId}
              onChange={(e) => setIngredientId(e.target.value)}
              required
            >
              <option value="">Selecciona un ingrediente</option>

              <IngredientOptions products={products} />
            </select>
          </label>

          <label style={labelStyle}>
            Cantidad recibida
            <input
              style={fieldStyle}
              type="number"
              min="0.001"
              step="any"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              required
            />
          </label>

          <label style={labelStyle}>
            Nombre del proveedor
            <input
              style={fieldStyle}
              type="text"
              placeholder="Ej.: Carnes del Valle S.A."
              value={supplier}
              onChange={(e) => setSupplier(e.target.value)}
              required
            />
          </label>

          <label style={labelStyle}>
            Precio unitario (opcional, COP o USD)
            <input
              style={fieldStyle}
              type="number"
              min="0.0001"
              step="any"
              value={unitCost}
              onChange={(e) => setUnitCost(e.target.value)}
              placeholder="Ej.: 12000"
            />
          </label>

          <label style={labelStyle}>
            Local receptor (1-14)
            <select
              style={fieldStyle}
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              required
            >
              <LocationOptions />
            </select>
          </label>

          <button
            type="submit"
            disabled={saving || products.length === 0}
            style={{
              padding: 14,
              border: "none",
              borderRadius: 9,
              background: "#8b4513",
              color: "white",
              fontWeight: "bold",
              cursor: "pointer",
            }}
          >
            {saving ? "Registrando..." : "Registrar entrega"}
          </button>
        </form>
      )}
    </main>
  );
}
