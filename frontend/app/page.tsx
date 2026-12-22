import ChatBox from "@/components/ChatBox";

export default function Home() {
  return (
    <main className="relative flex h-dvh flex-col overflow-hidden bg-cream text-ink">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="animate-drift absolute -left-32 -top-40 h-[28rem] w-[28rem] rounded-full bg-aether/10 blur-3xl" />
        <div className="animate-drift absolute -right-28 top-1/4 h-[24rem] w-[24rem] rounded-full bg-aurora/10 blur-3xl [animation-delay:-6s]" />
        <div className="absolute bottom-[-12rem] left-1/3 h-[26rem] w-[26rem] rounded-full bg-gold/10 blur-3xl" />
      </div>
      <ChatBox />
    </main>
  );
}
