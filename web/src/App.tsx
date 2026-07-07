import { Footer } from "./components/Footer";
import { Hero } from "./components/Hero";
import { Nav } from "./components/Nav";
import { CapabilitiesSection } from "./sections/CapabilitiesSection";
import { ExpansionSection } from "./sections/ExpansionSection";
import { OperationsSection } from "./sections/OperationsSection";
import { Overview } from "./sections/Overview";
import { PowerFlowSection } from "./sections/PowerFlowSection";
import { SystemSection } from "./sections/SystemSection";

export default function App() {
  return (
    <div className="min-h-screen">
      <Nav />
      <main>
        <Hero />
        <Overview />
        <SystemSection />
        <OperationsSection />
        <PowerFlowSection />
        <ExpansionSection />
        <CapabilitiesSection />
      </main>
      <Footer />
    </div>
  );
}
