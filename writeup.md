# Connectify Global Take-Home Assignment Write-Up

### 1. Design Decisions: AI vs. Self
I designed the REST API routing structure, the ledger's audit model, and the SQLite schema. I utilized an AI tool to bootstrap standard SQLAlchemy boilerplate, Pydantic schemas, and write the custom HTML/CSS/JS frontend Admin Dashboard to make the application testable visually.

### 2. Architectural Choices and Trade-offs
- **Rules Engine**: Configured to read dynamically from a JSON file (`config/rules_config.json`). This ensures configurations (base values, weekend multipliers, point caps) are easily editable without rewriting code. *Trade-off*: Simple and fast, but lacks dynamic runtime updates through a UI compared to storing rules in database tables.
- **Ledger Engine**: Built as an immutable record of `Credit`, `Debit`, and `Reversal` transactions. A user's balance is dynamically computed by summing their ledger records. *Trade-off*: Guarantees a fully auditable financial ledger where records cannot be manipulated. However, balance queries might scale poorly for users with millions of entries (which can be resolved in production with a cache-aside balance read model).

### 3. AI Code Corrections
During testing and linting, I corrected several generated snippets:
1. **Pydantic/Python Deprecations**: The tool suggested `class Config` and `datetime.utcnow()`, which are deprecated. I rewrote these to use `ConfigDict` and `datetime.now(timezone.utc).replace(tzinfo=None)`.
2. **SQLite Testing State**: I added SQLAlchemy's `StaticPool` in the test client database setup to prevent multiple connection pools from destroying the schemas in SQLite's `:memory:` space.
