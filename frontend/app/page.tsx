import Nav from "@/components/Nav";
import Hero from "@/components/landing/Hero";
import Features from "@/components/landing/Features";
import HowItWorks from "@/components/landing/HowItWorks";
import Faq from "@/components/landing/Faq";
import Footer from "@/components/landing/Footer";

export default function HomePage() {
  return (
    <>
      <Nav />
      <Hero />
      <Features />
      <HowItWorks />
      <Faq />
      <Footer />
    </>
  );
}
