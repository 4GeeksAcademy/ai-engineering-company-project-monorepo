import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { supplierApi } from './api';
import { CATEGORIES, CATEGORY_LABELS, COUNTRIES, currencyForCountry } from './constants';
import type { Category, Country, Supplier, SupplierCreatePayload } from './types';

function formatRate(rate: number, currency: Supplier['currency']) {
  return new Intl.NumberFormat(currency === 'COP' ? 'es-CO' : 'en-US', {
    style: 'currency',
    currency,
    maximumFractionDigits: currency === 'COP' ? 0 : 2,
  }).format(rate);
}

function App() {
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [countryFilter, setCountryFilter] = useState<Country | ''>('');
  const [categoryFilter, setCategoryFilter] = useState<Category | ''>('');
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState('');
  const [notice, setNotice] = useState('');
  const [saving, setSaving] = useState(false);
  const [busySupplierIds, setBusySupplierIds] = useState<number[]>([]);
  const [rateDrafts, setRateDrafts] = useState<Record<number, string>>({});
  const [formError, setFormError] = useState('');
  const [form, setForm] = useState({
    name: '',
    country: 'Colombia' as Country,
    categories: [] as Category[],
    rate_per_unit: '',
    status: 'active' as Supplier['status'],
    contact_email: '',
    notes: '',
  });

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setListError('');
    supplierApi.list({
      country: countryFilter || undefined,
      category: categoryFilter || undefined,
    })
      .then((data) => {
        if (!cancelled) setSuppliers(data);
      })
      .catch((error: unknown) => {
        if (!cancelled) setListError(error instanceof Error ? error.message : 'Unable to load suppliers.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [countryFilter, categoryFilter]);

  const activeCount = useMemo(
    () => suppliers.filter((supplier) => supplier.status === 'active').length,
    [suppliers],
  );

  function showNotice(message: string) {
    setNotice(message);
    window.setTimeout(() => setNotice(''), 4000);
  }

  function applySupplierUpdate(updated: Supplier) {
    setSuppliers((current) => current.map((supplier) => supplier.id === updated.id ? updated : supplier));
  }

  function setBusy(id: number, busy: boolean) {
    setBusySupplierIds((ids) => busy ? [...ids, id] : ids.filter((item) => item !== id));
  }

  async function submitRegistration(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError('');
    setNotice('');
    const rate = Number(form.rate_per_unit);
    if (!form.name.trim()) return setFormError('Enter a supplier name.');
    if (!form.categories.length) return setFormError('Select at least one category.');
    if (!Number.isFinite(rate) || rate <= 0) return setFormError('Rate per unit must be greater than zero.');

    const payload: SupplierCreatePayload = {
      name: form.name.trim(),
      country: form.country,
      categories: form.categories,
      rate_per_unit: rate,
      currency: currencyForCountry(form.country),
      status: form.status,
      ...(form.contact_email.trim() ? { contact_email: form.contact_email.trim() } : {}),
      ...(form.notes.trim() ? { notes: form.notes.trim() } : {}),
    };

    setSaving(true);
    try {
      const created = await supplierApi.create(payload);
      const matchesCurrentFilters = (!countryFilter || created.country === countryFilter)
        && (!categoryFilter || created.categories.includes(categoryFilter));
      if (matchesCurrentFilters) {
        setSuppliers((current) => [created, ...current]);
      }
      setForm({
        name: '', country: 'Colombia', categories: [], rate_per_unit: '',
        status: 'active', contact_email: '', notes: '',
      });
      showNotice(`${created.name} was registered successfully.`);
      try {
        const refreshed = await supplierApi.list({
          country: countryFilter || undefined,
          category: categoryFilter || undefined,
        });
        setSuppliers(refreshed);
      } catch (error: unknown) {
        setListError(error instanceof Error ? error.message : 'Supplier was saved, but the list could not be refreshed.');
      }
    } catch (error: unknown) {
      setFormError(error instanceof Error ? error.message : 'Unable to register this supplier.');
    } finally {
      setSaving(false);
    }
  }

  async function saveRate(supplier: Supplier) {
    const rate = Number(rateDrafts[supplier.id] ?? supplier.rate_per_unit);
    if (!Number.isFinite(rate) || rate <= 0) {
      showNotice('Rate per unit must be greater than zero.');
      return;
    }
    setBusy(supplier.id, true);
    setNotice('');
    try {
      const updated = await supplierApi.updateRate(supplier.id, rate);
      applySupplierUpdate(updated);
      setRateDrafts((drafts) => ({ ...drafts, [supplier.id]: String(updated.rate_per_unit) }));
      showNotice(`Rate updated for ${updated.name}.`);
    } catch (error: unknown) {
      showNotice(error instanceof Error ? error.message : 'Unable to update the rate.');
    } finally {
      setBusy(supplier.id, false);
    }
  }

  async function toggleStatus(supplier: Supplier) {
    const nextStatus = supplier.status === 'active' ? 'suspended' : 'active';
    setBusy(supplier.id, true);
    setNotice('');
    try {
      const updated = await supplierApi.updateStatus(supplier.id, nextStatus);
      applySupplierUpdate(updated);
      showNotice(`${updated.name} is now ${updated.status}.`);
    } catch (error: unknown) {
      showNotice(error instanceof Error ? error.message : 'Unable to update supplier status.');
    } finally {
      setBusy(supplier.id, false);
    }
  }

  function toggleCategory(category: Category) {
    setForm((current) => ({
      ...current,
      categories: current.categories.includes(category)
        ? current.categories.filter((item) => item !== category)
        : [...current.categories, category],
    }));
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#directory" aria-label="Brasaland home">
          <span className="brand-mark">B</span>
          <span><strong>brasaland</strong><small>INTERNAL OPERATIONS</small></span>
        </a>
        <div className="nav-heading">WORKSPACE</div>
        <nav aria-label="Application navigation">
          <a className="nav-item active" href="#directory">
            <span className="nav-icon">▦</span> Supplier Directory
          </a>
        </nav>
        <div className="sidebar-footer"><span className="avatar">LF</span><span><strong>Lucía Fernández</strong><small>Procurement Manager</small></span></div>
      </aside>

      <main className="main-content" id="directory">
        <header className="topbar"><span>Procurement <span className="breadcrumb-separator">/</span> Supplier Directory</span><span className="workspace-tag"><span className="online-dot" /> Internal workspace</span></header>
        <div className="page-wrap">
          <section className="page-heading">
            <div><div className="eyebrow">PROCUREMENT · DIRECTORY</div><h1>Supplier Directory</h1><p>Manage supplier relationships, rates, and availability across markets.</p></div>
            <a className="button button-primary heading-action" href="#register"><span aria-hidden="true">＋</span> Add supplier</a>
          </section>

          <section className="summary-grid" aria-label="Directory summary">
            <article className="summary-card"><span className="summary-label">Suppliers shown</span><strong>{loading ? '—' : suppliers.length}</strong><span className="summary-caption">Matching current filters</span></article>
            <article className="summary-card"><span className="summary-label">Active suppliers</span><strong>{loading ? '—' : activeCount}</strong><span className="summary-caption"><span className="inline-dot green" /> Available for procurement</span></article>
            <article className="summary-card"><span className="summary-label">Markets</span><strong>02</strong><span className="summary-caption">Colombia &amp; United States</span></article>
          </section>

          {notice && <div className="notice" role="status"><span className="notice-check">✓</span>{notice}<button className="notice-dismiss" onClick={() => setNotice('')} aria-label="Dismiss message">×</button></div>}

          <section className="panel directory-panel">
            <div className="panel-heading"><div><h2>All suppliers</h2><p>Live supplier records from the Brasaland directory</p></div><span className="record-count">{loading ? 'Loading…' : `${suppliers.length} records`}</span></div>
            <div className="filters" aria-label="Filter suppliers">
              <label className="filter-control"><span>COUNTRY</span><select value={countryFilter} onChange={(event) => setCountryFilter(event.target.value as Country | '')}><option value="">All countries</option>{COUNTRIES.map((country) => <option key={country} value={country}>{country}</option>)}</select></label>
              <label className="filter-control"><span>CATEGORY</span><select value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value as Category | '')}><option value="">All categories</option>{CATEGORIES.map((category) => <option key={category} value={category}>{CATEGORY_LABELS[category]}</option>)}</select></label>
              {(countryFilter || categoryFilter) && <button className="clear-filters" onClick={() => { setCountryFilter(''); setCategoryFilter(''); }}>Clear filters</button>}
            </div>
            {listError ? <div className="state-message error-state"><span className="state-icon">!</span><strong>Couldn’t load suppliers</strong><p>{listError}</p><button className="button button-secondary" onClick={() => {
              setLoading(true);
              setListError('');
              supplierApi.list({ country: countryFilter || undefined, category: categoryFilter || undefined })
                .then(setSuppliers)
                .catch((error: unknown) => setListError(error instanceof Error ? error.message : 'Unable to load suppliers.'))
                .finally(() => setLoading(false));
            }}>Try again</button></div>
            : loading ? <div className="state-message"><span className="spinner" /><p>Loading supplier records…</p></div>
            : suppliers.length === 0 ? <div className="state-message"><span className="state-icon muted">⌕</span><strong>No suppliers found</strong><p>Try another country or category, or register a new supplier.</p></div>
            : <div className="table-scroll"><table><thead><tr><th>SUPPLIER</th><th>COUNTRY</th><th>CATEGORIES</th><th>RATE / UNIT</th><th>STATUS</th><th className="actions-heading">ACTIONS</th></tr></thead><tbody>
              {suppliers.map((supplier) => <tr key={supplier.id}>
                <td><div className="supplier-name">{supplier.name}</div><div className="supplier-email">{supplier.contact_email || 'No contact email'}</div></td>
                <td><span className="country-cell"><span className={`flag-dot ${supplier.country === 'Colombia' ? 'colombia' : 'usa'}`} />{supplier.country}</span></td>
                <td><div className="category-list">{supplier.categories.map((category) => <span className="category-chip" key={category}>{CATEGORY_LABELS[category]}</span>)}</div></td>
                <td><div className="rate-editor"><label className="sr-only" htmlFor={`rate-${supplier.id}`}>Rate per unit for {supplier.name}</label><input id={`rate-${supplier.id}`} type="number" min="0.01" step="any" value={rateDrafts[supplier.id] ?? String(supplier.rate_per_unit)} onChange={(event) => setRateDrafts((drafts) => ({ ...drafts, [supplier.id]: event.target.value }))} /><span className="currency-label">{supplier.currency}</span><button className="save-rate" disabled={busySupplierIds.includes(supplier.id) || Number(rateDrafts[supplier.id] ?? supplier.rate_per_unit) === supplier.rate_per_unit} onClick={() => saveRate(supplier)} aria-label={`Save rate for ${supplier.name}`} title="Save rate">↵</button></div><div className="rate-display">{formatRate(supplier.rate_per_unit, supplier.currency)} per unit</div></td>
                <td><span className={`status-pill ${supplier.status}`}><span className="status-dot" />{supplier.status === 'active' ? 'Active' : 'Suspended'}</span></td>
                <td><button className={`status-action ${supplier.status === 'active' ? 'suspend-action' : 'activate-action'}`} disabled={busySupplierIds.includes(supplier.id)} onClick={() => toggleStatus(supplier)}>{busySupplierIds.includes(supplier.id) ? 'Saving…' : supplier.status === 'active' ? 'Suspend' : 'Activate'}</button></td>
              </tr>)}
            </tbody></table></div>}
            {!loading && !listError && suppliers.length > 0 && <div className="table-footnote">Rates are shown in the supplier’s local currency. Use the rate field to edit.</div>}
          </section>

          <section className="panel registration-panel" id="register">
            <div className="panel-heading"><div><span className="section-kicker">NEW PARTNER</span><h2>Register a supplier</h2><p>Add a supplier to the shared procurement directory.</p></div><span className="form-required"><span>*</span> Required fields</span></div>
            <form onSubmit={submitRegistration} noValidate>
              <div className="form-grid">
                <label className="form-field"><span>Supplier name <b>*</b></span><input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="e.g. Acme Foods LLC" /></label>
                <label className="form-field"><span>Country <b>*</b></span><select required value={form.country} onChange={(event) => setForm({ ...form, country: event.target.value as Country })}>{COUNTRIES.map((country) => <option key={country}>{country}</option>)}</select></label>
                <label className="form-field"><span>Rate per unit <b>*</b></span><div className="input-with-suffix"><input required type="number" min="0.01" step="any" value={form.rate_per_unit} onChange={(event) => setForm({ ...form, rate_per_unit: event.target.value })} placeholder="0.00" /><span>{currencyForCountry(form.country)}</span></div><small>Currency is set automatically based on country.</small></label>
                <label className="form-field"><span>Status <b>*</b></span><select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as Supplier['status'] })}><option value="active">Active</option><option value="suspended">Suspended</option></select></label>
                <fieldset className="form-field category-field"><legend>Categories <b>*</b></legend><div className="category-options">{CATEGORIES.map((category) => <label key={category} className={`category-option ${form.categories.includes(category) ? 'selected' : ''}`}><input type="checkbox" checked={form.categories.includes(category)} onChange={() => toggleCategory(category)} /><span className="checkbox-mark">✓</span>{CATEGORY_LABELS[category]}</label>)}</div><small>Select at least one category.</small></fieldset>
                <label className="form-field"><span>Contact email <em>Optional</em></span><input type="email" value={form.contact_email} onChange={(event) => setForm({ ...form, contact_email: event.target.value })} placeholder="name@company.com" /></label>
                <label className="form-field notes-field"><span>Internal notes <em>Optional</em></span><textarea rows={3} value={form.notes} onChange={(event) => setForm({ ...form, notes: event.target.value })} placeholder="Add delivery details, terms, or other notes for the procurement team…" /></label>
              </div>
              {formError && <div className="form-error" role="alert"><span>!</span>{formError}</div>}
              <div className="form-footer"><span>Supplier details can be updated at any time.</span><button className="button button-primary" type="submit" disabled={saving}>{saving ? <><span className="button-spinner" /> Saving supplier…</> : 'Register supplier'}</button></div>
            </form>
          </section>
          <footer className="page-footer">Brasaland Procurement <span>·</span> Internal use only</footer>
        </div>
      </main>
    </div>
  );
}

export default App;
