# PLAIN Programming Language - Marketing Website

This is the marketing website for the PLAIN programming language.

## About PLAIN

**PLAIN** = **P**rogramming **L**anguage - **A**ble, **I**ntuitive, and **N**atural

PLAIN is a programming language designed to be approachable without sacrificing competence. It prioritizes clear thinking over clever syntax, natural readability over terse notation, and honest capability over complex features.

## Website Structure

```
marketing-website/
├── index.html              # Home page
├── features.html           # Features overview
├── getting-started.html    # Installation and first steps
├── examples.html           # Code examples
├── css/
│   └── styles.css         # All styles
├── js/
│   └── site.js            # Mobile menu button
├── images/                # Images and assets
└── docs/                  # Documentation links
```

## Pages

### Home (index.html)
- Hero section with code example
- What's new in the current release (update the hero pill and this section for each release)
- Why PLAIN?
- Philosophy overview
- Code comparison
- Key features
- Use cases
- Contact information

### Features (features.html)
- Natural, readable syntax
- Explicit over implicit
- Type prefixes
- Built-in error handling
- String interpolation
- Records & custom types
- Module system

### Getting Started (getting-started.html)
- Download links for the current Linux packages (update the version in the links for each release)
- Building from source: prerequisites and steps
- First program tutorial
- Quick tips
- Common issues
- Next steps

### Examples (examples.html)
- Hello World
- Fibonacci sequence
- Working with lists
- Error handling
- Records (custom types)
- Loop with step

## Design

The website uses a clean, modern design with:
- Dark hero, page-header and call-to-action bands with a teal glow
- Card-based layouts
- Syntax-highlighted code examples
- Responsive design from 320px phones to ultrawide monitors, with a menu button below 860px
- Light and dark themes, chosen from the visitor's system setting
- Clear typography and spacing

## Color Scheme

- Brand: Teal (#0f766e)
- Success: Green (#059669)
- Accent: Amber (#f59e0b)
- Code background: Dark slate (#0f172a)
- All colours are set in the `theme` and `Design tokens` blocks at the top of `css/styles.css`
- Syntax highlighting: Pink, green, yellow, blue

## Running Locally

Simply open any HTML file in a web browser. No build process required.

```bash
# Open in default browser (macOS)
open index.html

# Open in default browser (Linux)
xdg-open index.html

# Open in default browser (Windows)
start index.html
```

Or use a simple HTTP server:

```bash
# Python 3
python -m http.server 8000

# Node.js (with http-server)
npx http-server

# Then visit http://localhost:8000
```

## Deployment

This is a static website and can be deployed to:
- GitHub Pages
- Netlify
- Vercel
- Any static hosting service

## Credits

- **Design inspiration**: Steps Programming Language marketing website
- **Developer**: Chuck Finch
- **Company**: Fragillidæ Software

## License

MIT License - See main PLAIN repository for details

## Contact

**Chuck Finch**  
Fragillidæ Software  
221 Walden Court  
East Moriches, NY 11940  

Phone: (631) 276-9068  
Email: info@fragillidaesoftware.com

