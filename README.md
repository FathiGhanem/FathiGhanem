<div align="center">

<img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=800&size=30&pause=1000&color=00FFC6&center=true&vCenter=true&width=820&height=60&lines=fathi+ghanem;backend+engineer+%E2%80%94+java+%C2%B7+python+%C2%B7+go;founder+%40+fggstore.com+since+2018;i+build+the+systems+that+sell+the+games" alt="Fathi Ghanem" />

<br/>

**`AMMAN, JORDAN`** &nbsp;·&nbsp; **`UTC+3`** &nbsp;·&nbsp; **`ALWAYS ONLINE`**

[![Portfolio](https://img.shields.io/badge/fathighanem.com-enter_player1-6E00FF?style=flat-square&labelColor=0D1117)](https://fathighanem.com)
[![fggstore](https://img.shields.io/badge/fggstore.com-visit_the_store-00FFC6?style=flat-square&labelColor=0D1117)](https://fggstore.com)
[![LinkedIn](https://img.shields.io/badge/linkedin-connect-0077B5?style=flat-square&labelColor=0D1117&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/fathi-ghanem/)
[![Email](https://img.shields.io/badge/email-say_hi-D14836?style=flat-square&labelColor=0D1117&logo=gmail&logoColor=white)](mailto:fathii.ghanem@gmail.com)
[![Discord](https://img.shields.io/badge/discord-squad_up-5865F2?style=flat-square&labelColor=0D1117&logo=discord&logoColor=white)](https://discord.com/users/427811426829205504)

</div>

---

```console
$ systemctl status fathi.service

● fathi.service — Backend Engineer / Gaming Commerce Operator
     Loaded: loaded (/etc/systemd/system/fathi.service; enabled; vendor preset: caffeinated)
     Active: active (running) since 2018; 8y uptime
   Main PID: 1337 (fggstore)
      Tasks: 4 (limit: sleep)
     CGroup: /system.slice/fathi.service
             ├─1337 fggstore   --region=MENA --fulfillment=automated --hours=24/7
             ├─1338 spring-boot --profile=enterprise --scale=national
             ├─1339 player1     --serve=fathighanem.com --stack=angular
             └─1340 dualsense   --input=/dev/controller --purpose=research
```

---

## `~` THE ARCHITECTURE

I run three services. They share a database and a caffeine budget.

```
                            ┌───────────────────────────┐
                            │       fathi.ghanem        │
                            │  CS grad '25 · 8y shipping│
                            └─────────────┬─────────────┘
                                          │
        ┌─────────────────────────────────┼─────────────────────────────────┐
        │                                 │                                 │
        ▼                                 ▼                                 ▼
┌───────────────────┐          ┌────────────────────┐          ┌────────────────────┐
│    THE DAY JOB    │          │     FGGSTORE       │          │      THE LAB       │
│                   │          │                    │          │                    │
│ enterprise java   │          │ gaming e-commerce  │          │ whatever i can't   │
│ spring boot       │          │ founded 2018       │          │ stop thinking      │
│ national scale    │          │ digital goods      │          │ about at 2am       │
│ real users, real  │          │ mine. top to       │          │                    │
│ consequences      │          │ bottom.            │          │ ships or dies      │
└───────────────────┘          └────────────────────┘          └────────────────────┘
   pays the bills                 the real degree                 keeps it fun
```

---

## `~` FGGSTORE.COM — THE ONE I OWN

I opened a gaming storefront in **2018**, before my first CS lecture. It's still running. Everything under it, I built.

That's not a side project on a résumé — it's eight years of being the engineer, the support desk, the ops team and the person who eats the loss when something breaks at 3am. It's where I learned what "production" actually means.

**What's running under the hood:**

| System | What it does |
|---|---|
| **Auto-fulfillment** | Order lands → key delivered. No human in the loop. |
| **Payment rails** | Local payment parsing built for how MENA actually pays, not how Stripe assumes it does. |
| **Price intelligence** | Multi-region catalog pricing across dozens of storefronts, reconciled automatically. |
| **LLM support agent** | Answers store DMs. Trained on 1,100+ real customer conversations. Converts better than I do. |
| **Content pipeline** | Automated gaming news → translated → rendered → published. Runs itself. |

> Gaming e-commerce isn't "an online shop that sells games." It's inventory that doesn't physically exist, payments that don't behave, regional pricing that shifts hourly, and customers who want it delivered *now*. I've been solving that since I was in high school.

---

## `~` THE LOADOUT

```yaml
core:
  java:     [ Java 17, Spring Boot, DDD, modular monolith ]
  python:   [ automation, scraping, data pipelines, image generation ]
  go:       [ microservices, LLM agents, high-throughput workers ]

data:
  stores:   [ PostgreSQL, Redis ]
  patterns: [ event-driven, async workers, idempotent fulfillment ]

ship:
  infra:    [ Docker, Kubernetes (k3s), Hetzner, nginx ]
  ci:       [ GitHub Actions, Railway ]
  daily:    [ Linux, Zsh, IntelliJ, git ]

also:
  web:      [ Next.js, Angular, TypeScript ]
  creative: [ Three.js, Remotion, SVG animation ]

domain:
  known_for: [ digital goods fulfillment, payment integration,
               marketplace pricing, LLM in production ]
```

---

## `~` CURRENTLY DEPLOYING

<table>
<tr>
<td width="33%" valign="top">

### 🎓 Khreejo by FGG
Graduation memory products for the Arab market — custom signature books, class yearbooks, digital keepsakes.

`Next.js` `Spring Boot` `print pipeline`

**`STATUS: BUILDING`**

</td>
<td width="33%" valign="top">

### 🤖 Store Agent
LLM support agent living in FGGStore's DMs. Learned from real conversations, not a prompt guess.

`Go` `Gemini` `conversation design`

**`STATUS: IN PROD`**

</td>
<td width="33%" valign="top">

### ⚙️ Store Automation
The unglamorous engine room — scrapers, multi-region price intelligence, automated content pipelines that publish without me.

`Python` `Selenium` `Pillow`

**`STATUS: IN PROD`**

</td>
</tr>
</table>

---

## `~` TROPHY CABINET

```
🏆  PLATINUM ─ "Ships While I Sleep"
    Built fulfillment that delivers orders at 4am without waking me up.

🥇  GOLD ─ "Cold Start"
    Opened fggstore.com in 2018. Before university. Before I knew what
    a REST API was. Still running it.

🥇  GOLD ─ "Cleared the Enterprise Raid"
    Dropped into an unfamiliar enterprise Java stack and shipped to
    production for a system operating at national scale, where "it
    works on my machine" is not a defence.

🥈  SILVER ─ "Speaks Both Languages"
    Fluent in Spring Boot AND in what a 17-year-old customer means
    when they message "بدي كود" at midnight.

🥈  SILVER ─ "Reads the Room"
    Discovered that backing off when a customer isn't convinced
    converts better than pushing. Shipped it into the bot.

🔒  LOCKED ─ "Sleep Schedule"
    0.0% of players have earned this trophy.
```

---

## `~` WHY THE GAMING THING ISN'T A GIMMICK

I don't put "gamer" on my profile for the aesthetic. I've spent eight years selling to gamers, supporting gamers and being one — which means when I design a checkout flow, a pricing model or a support conversation, I already know how the person on the other end thinks. Most engineers building for this market are guessing. I'm not.

Also, yes: **competitive FPS after deploys**, RPGs on weekends, and `GG WP` is a legitimate commit message in my repos.

---

## `~` TELEMETRY

<div align="center">

<img height="165" src="https://github-readme-stats.vercel.app/api?username=FathiGhanem&show_icons=true&hide_border=true&bg_color=0D1117&title_color=00FFC6&icon_color=00FFC6&text_color=C9D1D9&include_all_commits=true&rank_icon=github" />
<img height="165" src="https://streak-stats.demolab.com?user=FathiGhanem&hide_border=true&background=0D1117&ring=00FFC6&fire=00FFC6&currStreakLabel=00FFC6&sideLabels=00FFC6&currStreakNum=C9D1D9&sideNums=C9D1D9&dates=555555" />

</div>

---

<div align="center">

### `~` OPEN CONNECTIONS

**Hiring backend?** I ship Java/Spring at enterprise scale and I've never had a manager tell me what "production down" feels like — I already knew.

**Building in gaming or e-commerce?** I've made every mistake in this space already. Let's talk before you make them too.

Full case studies and the long version of all of this → **[fathighanem.com](https://fathighanem.com)**

<br/>

[![Portfolio](https://img.shields.io/badge/🎮_fathighanem.com-6E00FF?style=for-the-badge&labelColor=0D1117)](https://fathighanem.com)
[![fggstore](https://img.shields.io/badge/🛒_fggstore.com-00FFC6?style=for-the-badge&labelColor=0D1117)](https://fggstore.com)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white&labelColor=0D1117)](https://www.linkedin.com/in/fathi-ghanem/)
[![Gmail](https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white&labelColor=0D1117)](mailto:fathii.ghanem@gmail.com)
[![Discord](https://img.shields.io/badge/Discord-5865F2?style=for-the-badge&logo=discord&logoColor=white&labelColor=0D1117)](https://discord.com/users/427811426829205504)

<br/>

```
$ exit
> connection closed. store stays open.
```

<img src="https://komarev.com/ghpvc/?username=FathiGhanem&label=VISITORS&color=00FFC6&style=flat-square&labelColor=0D1117" />

</div>
