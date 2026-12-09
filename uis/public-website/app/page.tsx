export default function Home() {
  return (
    <main>
      <header>
        <nav>
          <h1>HealthCore</h1>
          <ul>
            <li><a href="#services">Services</a></li>
            <li><a href="#clinics">Clinics</a></li>
            <li><a href="#about">About</a></li>
            <li><a href="/login" className="btn">Login</a></li>
          </ul>
        </nav>
      </header>

      <section className="hero">
        <h1>Healthcare that fits your life</h1>
        <p>Same-day appointments, extended hours, bilingual care</p>
        <a href="#contact" className="btn btn-primary">Book an Appointment</a>
      </section>

      <section id="services" className="services">
        <h2>Our Services</h2>
        <div className="service-grid">
          <article className="service-card">
            <h3>Primary Care</h3>
            <p>Comprehensive healthcare for you and your family</p>
          </article>
          <article className="service-card">
            <h3>Specialist Consultations</h3>
            <p>Expert specialists for specialized health needs</p>
          </article>
          <article className="service-card">
            <h3>Chronic Disease Management</h3>
            <p>Ongoing support for managing chronic conditions</p>
          </article>
          <article className="service-card">
            <h3>Preventive Health</h3>
            <p>Wellness programs and preventive care services</p>
          </article>
        </div>
      </section>

      <section id="clinics" className="clinics">
        <h2>Find a Clinic Near You</h2>
        <div className="clinic-grid">
          <article className="clinic-card">
            <h3>Austin Central</h3>
            <p>Austin, Texas</p>
            <p>+1-512-340-8800</p>
            <p>Mo-Fr 7:00-20:00, Sa 9:00-15:00</p>
            <a href="#contact">Book Now</a>
          </article>
          <article className="clinic-card">
            <h3>Austin North</h3>
            <p>Austin, Texas</p>
            <p>+1-512-340-8810</p>
            <p>Mo-Fr 8:00-19:00</p>
            <a href="#contact">Book Now</a>
          </article>
          <article className="clinic-card">
            <h3>San Antonio</h3>
            <p>San Antonio, Texas</p>
            <p>+1-210-720-4400</p>
            <p>Mo-Fr 8:00-19:00</p>
            <a href="#contact">Book Now</a>
          </article>
        </div>
      </section>

      <section id="about" className="about">
        <h2>About HealthCore</h2>
        <p>
          Since 2011, HealthCore has been providing accessible, high-quality healthcare
          across multiple locations. We&apos;re committed to making healthcare convenient and
          caring, with same-day bookings and bilingual support.
        </p>
      </section>

      <section id="contact" className="contact">
        <h2>Get in Touch</h2>
        <p>Ready to schedule an appointment? Contact us today.</p>
        <a href="/register" className="btn btn-primary">Create Account</a>
        <a href="/login" className="btn">Already a Patient?</a>
      </section>

      <footer>
        <p>&copy; 2024 HealthCore. All rights reserved.</p>
        <p>HIPAA compliant | GDPR compliant</p>
      </footer>

      <style jsx>{`
        nav {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 1rem 2rem;
          border-bottom: 1px solid #eee;
        }

        nav ul {
          display: flex;
          list-style: none;
          gap: 2rem;
          align-items: center;
        }

        nav a {
          text-decoration: none;
          color: #333;
          transition: color 0.3s;
        }

        nav a:hover {
          color: #0066cc;
        }

        .hero {
          text-align: center;
          padding: 4rem 2rem;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
        }

        .hero h1 {
          font-size: 3rem;
          margin-bottom: 1rem;
        }

        .hero p {
          font-size: 1.2rem;
          margin-bottom: 2rem;
        }

        .btn {
          display: inline-block;
          padding: 0.75rem 1.5rem;
          text-decoration: none;
          border-radius: 4px;
          transition: all 0.3s;
          font-weight: 500;
        }

        .btn-primary {
          background: #0066cc;
          color: white;
        }

        .btn-primary:hover {
          background: #0052a3;
        }

        .btn {
          background: white;
          color: #333;
          border: 2px solid #333;
        }

        .btn:hover {
          background: #f0f0f0;
        }

        section {
          padding: 3rem 2rem;
        }

        h2 {
          margin-bottom: 2rem;
          font-size: 2rem;
        }

        .service-grid,
        .clinic-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
          gap: 2rem;
        }

        .service-card,
        .clinic-card {
          border: 1px solid #eee;
          padding: 1.5rem;
          border-radius: 8px;
          transition: all 0.3s;
        }

        .service-card:hover,
        .clinic-card:hover {
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
        }

        .clinic-card a {
          display: block;
          margin-top: 1rem;
          color: #0066cc;
          text-decoration: none;
        }

        .clinic-card a:hover {
          text-decoration: underline;
        }

        .about {
          background: #f5f7f2;
        }

        .contact {
          text-align: center;
          background: #667eea;
          color: white;
        }

        .contact a {
          margin: 0.5rem;
        }

        footer {
          text-align: center;
          padding: 2rem;
          border-top: 1px solid #eee;
          background: #f9f9f9;
          font-size: 0.9rem;
          color: #666;
        }

        @media (max-width: 768px) {
          nav {
            flex-direction: column;
            gap: 1rem;
          }

          nav ul {
            flex-direction: column;
            gap: 1rem;
            width: 100%;
            text-align: center;
          }

          .hero h1 {
            font-size: 2rem;
          }

          section {
            padding: 2rem 1rem;
          }
        }
      `}</style>
    </main>
  );
}
