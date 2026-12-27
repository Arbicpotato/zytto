"""--zytto-code on what a coding session reads: source code stays as it is, and the private data in the files of a project does not. All invented."""
import unittest

from tests.test_code import engine, sent

CODE = {
    "typescript": '''
import { useCallback, useEffect, useMemo, useState } from "react";
import type { NextRequest } from "next/server";

export interface OrderListProps<TItem extends { id: string }> {
  items: readonly TItem[];
  onSelect?: (item: TItem) => Promise<void>;
  renderRow: (item: TItem, index: number) => React.ReactNode;
}

export function OrderList<TItem extends { id: string }>({ items, onSelect, renderRow }: OrderListProps<TItem>) {
  const [selected, setSelected] = useState<string | null>(null);
  const sorted = useMemo(() => [...items].sort((a, b) => a.id.localeCompare(b.id)), [items]);
  const handleClick = useCallback(async (item: TItem) => {
    setSelected((previous) => (previous === item.id ? null : item.id));
    await onSelect?.(item);
  }, [onSelect]);
  return (
    <ul className="flex flex-col gap-2 rounded-lg border p-4 dark:bg-slate-900" role="listbox">
      {sorted.map((item, index) => (
        <li key={item.id} aria-selected={selected === item.id} onClick={() => handleClick(item)}>{renderRow(item, index)}</li>
      ))}
    </ul>
  );
}
''',
    "python": '''
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Mapped, mapped_column, relationship

logger = logging.getLogger(__name__)


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped["Address"] = relationship(back_populates="customer", cascade="all, delete-orphan")
    hashed_password: Mapped[str] = mapped_column(String(255))

    def __repr__(self) -> str:
        return f"<Customer id={self.id!r}>"


@router.get("/customers/{customer_id}", response_model=CustomerRead, status_code=status.HTTP_200_OK)
async def read_customer(customer_id: int, session: AsyncSession = Depends(get_session)) -> Customer:
    if (customer := await session.get(Customer, customer_id)) is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer
''',
    "go": '''
package handler

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"time"
)

type Server struct {
	db     *sql.DB
	logger *slog.Logger
	mux    *http.ServeMux
}

func (s *Server) handleCreate(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
	defer cancel()

	var req struct {
		Name  string `json:"name" validate:"required,max=120"`
		Email string `json:"email" validate:"required,email"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		http.Error(w, "invalid body", http.StatusBadRequest)
		return
	}
	if errors.Is(ctx.Err(), context.DeadlineExceeded) {
		s.logger.Warn("timeout", "path", r.URL.Path)
	}
}
''',
    "rust": '''
use std::{collections::HashMap, sync::Arc};
use serde::{Deserialize, Serialize};
use tokio::sync::RwLock;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Session<'a> {
    pub token: &'a str,
    pub expires_at: Option<u64>,
}

impl<'a> Session<'a> {
    pub fn is_expired(&self, now: u64) -> bool {
        self.expires_at.map_or(false, |at| at <= now)
    }
}

pub async fn load(cache: Arc<RwLock<HashMap<String, Vec<u8>>>>, key: &str) -> anyhow::Result<Vec<u8>> {
    if let Some(bytes) = cache.read().await.get(key) {
        return Ok(bytes.clone());
    }
    anyhow::bail!("missing key: {key}")
}
''',
    "java": '''
package com.example.billing.service;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

@Service
public class InvoiceServiceImpl implements InvoiceService {
    private static final Logger LOGGER = LoggerFactory.getLogger(InvoiceServiceImpl.class);

    @Autowired
    private InvoiceRepository invoiceRepository;

    @Override
    @Transactional(readOnly = true)
    public Optional<Invoice> findById(Long id) {
        return invoiceRepository.findById(id).filter(invoice -> !invoice.isDeleted());
    }

    public BigDecimal total(List<InvoiceLine> lines) {
        return lines.stream().map(InvoiceLine::getAmount).reduce(BigDecimal.ZERO, BigDecimal::add);
    }
}
''',
    "csharp": '''
using System.Text.Json;
using Microsoft.EntityFrameworkCore;

namespace Billing.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public sealed class OrdersController(AppDbContext context, ILogger<OrdersController> logger) : ControllerBase
{
    [HttpGet("{id:guid}")]
    public async Task<ActionResult<OrderDto>> GetAsync(Guid id, CancellationToken cancellationToken)
    {
        var order = await context.Orders.AsNoTracking().FirstOrDefaultAsync(x => x.Id == id, cancellationToken);
        if (order is null)
        {
            logger.LogWarning("Order {OrderId} not found", id);
            return NotFound();
        }
        return Ok(new OrderDto(order.Id, order.Total));
    }
}
''',
    "php": '''
<?php

namespace App\\Http\\Controllers;

use App\\Models\\Order;
use Illuminate\\Http\\JsonResponse;
use Illuminate\\Http\\Request;

class OrderController extends Controller
{
    public function store(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'email' => ['required', 'email', 'unique:users,email'],
            'password' => 'required|min:8|confirmed',
        ]);
        $order = Order::query()->create($validated + ['user_id' => $request->user()->id]);

        return response()->json($order->fresh(), 201);
    }
}
''',
    "ruby": '''
class OrdersController < ApplicationController
  before_action :authenticate_user!
  before_action :set_order, only: %i[show edit update destroy]

  def create
    @order = current_user.orders.build(order_params)
    if @order.save
      redirect_to @order, notice: "Order was successfully created."
    else
      render :new, status: :unprocessable_entity
    end
  end

  private

  def order_params
    params.require(:order).permit(:name, :address, :phone, items_attributes: %i[id quantity _destroy])
  end
end
''',
    "cpp": '''
#include <algorithm>
#include <memory>
#include <string_view>
#include <vector>

template <typename T, std::size_t N>
class RingBuffer final {
public:
    constexpr RingBuffer() noexcept = default;
    [[nodiscard]] bool push(T&& value) {
        const auto next = (head_ + 1) % N;
        if (next == tail_.load(std::memory_order_acquire)) return false;
        data_[head_] = std::move(value);
        head_ = next;
        return true;
    }
private:
    alignas(64) std::atomic<std::size_t> tail_{0};
    std::size_t head_ = 0;
    std::array<T, N> data_{};
};
''',
    "kotlin": '''
class LoginViewModel @Inject constructor(private val repository: UserRepository) : ViewModel() {
    private val _uiState = MutableStateFlow<LoginUiState>(LoginUiState.Idle)
    val uiState: StateFlow<LoginUiState> = _uiState.asStateFlow()

    fun login(email: String, password: String) = viewModelScope.launch {
        _uiState.value = LoginUiState.Loading
        runCatching { repository.login(email.trim(), password) }
            .onSuccess { user -> _uiState.update { LoginUiState.Success(user) } }
            .onFailure { error -> Timber.e(error, "Login failed") }
    }
}
''',
    "sql": '''
CREATE TABLE IF NOT EXISTS customers (
    id          BIGSERIAL PRIMARY KEY,
    name        VARCHAR(120) NOT NULL,
    address     TEXT,
    phone       VARCHAR(32),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX CONCURRENTLY idx_customers_name ON customers USING btree (lower(name));
SELECT c.id, count(o.id) AS orders, coalesce(sum(o.total), 0) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
WHERE c.deleted_at IS NULL GROUP BY c.id HAVING count(o.id) > 3 ORDER BY 2 DESC LIMIT 50;
''',
    "docker": '''
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY . .
RUN pnpm run build

FROM nginx:1.27-alpine
COPY --from=builder /app/dist /usr/share/nginx/html
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://localhost:8080/health || exit 1
EXPOSE 8080
ENTRYPOINT ["/docker-entrypoint.sh"]
''',
    "workflow": '''
name: Build and test
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12", "3.13"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          python-version: ${{ matrix.python-version }}
      - name: Run the tests
        run: uv run pytest --cov=src --cov-report=xml -q
        env:
          API_TOKEN: ${{ secrets.API_TOKEN }}
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/test
''',
    "terraform": '''
resource "aws_s3_bucket" "assets" {
  bucket_prefix = "${var.project}-assets-"
  force_destroy = var.environment != "production"
}

resource "aws_iam_policy" "read_only" {
  name   = "assets-read-only"
  policy = data.aws_iam_policy_document.assets.json
}

variable "db_password" {
  type      = string
  sensitive = true
}
''',
    "shell": '''
#!/usr/bin/env bash
set -euo pipefail

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for file in "$SCRIPT_DIR"/migrations/*.sql; do
  [[ -e "$file" ]] || continue
  echo "applying $(basename "$file")"
  psql "$DATABASE_URL" --set ON_ERROR_STOP=1 --file "$file" >/dev/null 2>&1 || { echo "failed" >&2; exit 1; }
done
find . -name "*.log" -mtime +7 -print0 | xargs -0 rm -f
tar -xzvf backup.tar.gz -C /tmp && grep -rnE "TODO|FIXME" src/ | sort | uniq -c | head -n 20
''',
    "html": '''
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="/assets/main.css">
</head>
<body>
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" fill="none" stroke="currentColor" stroke-width="1.5">
    <path d="M12 6v6l4 2m5-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
  </svg>
  <form action="/login" method="post">
    <label for="email">Your email</label> <input id="email" name="email" type="email" placeholder="Your email" required>
    <label for="password">Password</label> <input id="password" name="password" type="password" autocomplete="current-password">
    <button type="submit" class="btn btn-primary">Sign in</button>
  </form>
</body>
</html>
''',
    "css": '''
:root {
  --color-primary: #2563eb;
  --shadow: 0 1px 3px rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1);
}
@media (min-width: 768px) and (prefers-reduced-motion: no-preference) {
  .card:hover::before { transform: translate3d(0, -2px, 0) scale(1.02); transition: transform 150ms cubic-bezier(0.4, 0, 0.2, 1); }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: clamp(1rem, 2vw, 2rem); }
}
''',
    "error": '''
TypeError: Cannot read properties of undefined (reading 'map')
    at OrderList (webpack-internal:///(app-pages-browser)/./src/components/OrderList.tsx:42:18)
    at renderWithHooks (webpack-internal:///./node_modules/react-dom/cjs/react-dom.development.js:11121:18)
npm ERR! code ENOENT
npm ERR! errno 1
error[E0502]: cannot borrow `cache` as mutable because it is also borrowed as immutable
  --> src/main.rs:27:5
FAILED tests/test_orders.py::test_total[EUR-3] - AssertionError: assert 12.5 == 13.0
''',
    "names of code": '''
const formattingTokensRegExp = /[a-z]o|(\\w)\\1*|''|'(''|[^'])+('|$)/g;
constructor(@Inject(FORWARD_REF_NAME) private token: InjectionToken, private readonly tokens: Token[]) {}
get<TInput = any, TResult = TInput>(typeOrToken: Type<TInput> | string | symbol): TResult;
const token = opts.info.connectionParams?.[key]; const secret = rows.map((item) => item.secret);
var name = getComponentName(ReactCurrentOwner$1.current.type); // see src/node/server/middlewares/index.ts#L64-L70
export type Password = z.infer<typeof passwordSchema>; let accessKey: string | undefined; password: *const u8
''',
}

# (what the file says, what nobody may read in it)
PROJECT = {
    ".env": ('''
NODE_ENV=production
PORT=3000
DATABASE_URL=postgres://ferretto:Kw7!mPz2q@db.ferretto-logistica.example:5432/orders
STRIPE_SECRET_KEY="live_9fK2mQ7xV4tB8nR3wL6y"
SMTP_PASSWORD=tulip-river-88
ADMIN_EMAIL=giulia.ferretto@example.org
''', ["Kw7!mPz2q", "ferretto", "9fK2mQ7xV4tB8nR3wL6y", "tulip-river-88", "giulia"]),
    "docker-compose.yml": ('''
services:
  db:
    image: postgres:16
    ports: ["5432:5432"]
    environment:
      POSTGRES_USER: quagliotti
      POSTGRES_PASSWORD: Tr4montana!9
  web:
    image: registry.example.com/quagliotti/web:1.4.2
    depends_on: [db]
''', ["uagliotti", "Tr4montana!9"]),
    "seed.sql": ('''
INSERT INTO companies (id, name) VALUES (1, 'BlueRiver'), (2, 'Active');
INSERT INTO clubs (id, name, address, phone, created_at) VALUES
  (1, 'GreenHill', 'Via dei Mulini 88', '059 1234567', '2026-05-12'),
  (2, 'Sunshine', '722, rue de Masse', '+33 6 14 65 16 19', '2026-05-13');
''', ["BlueRiver", "Active", "GreenHill", "Mulini 88", "059 1234567", "Sunshine", "rue de Masse", "14 65 16"]),
    "seed.ts": ('''
export const clubs: Club[] = [
  { id: 1, name: "BlueRiver", address: { street: "Via dei Mulini 88", zip: "41121" }, tags: ["gym", "pool"] },
  { id: 2, name: "Sunshine", email: "info@sunshine.example", active: true },
];
''', ["BlueRiver", "Mulini 88", "Sunshine", "info@"]),
    "customer.json": ('''
{
  "customer": {
    "firstName": "Rose",
    "lastName": "Page",
    "birthDate": "1984-03-07",
    "phone": "(555) 014-2277",
    "address": { "street": "12 Green Hill", "country": "Italy" }
  },
  "plan": "gold",
  "currency": "EUR"
}
''', ["Rose", "Page", "1984", "014-2277", "Green Hill"]),
    "customers.csv": ('''
id,name,email,phone,plan
17,Rose Page,rose.page@example.net,3471234567,gold
18,Marco Ferretto,m.ferretto@example.net,3479876543,silver
''', ["Rose", "Page", "Ferretto", "3471234567", "3479876543"]),
    "values.yaml": ('''
replicaCount: 2
contacts:
  - name: Rose Page
    phone: "+39 059 1234567"
    role: owner
ingress:
  hosts:
    - host: orders.ferretto-logistica.example
''', ["Rose", "Page", "059 1234567", "ferretto"]),
    "server.log": ('''
2026-12-03T10:14:22.118Z INFO  [http] POST /api/v1/orders 201 38ms user=quagliotti ip=93.184.216.34
2026-12-03T10:14:25.812Z ERROR [mail] could not send invoice 4471 to Rosa Quagliotti <rosa.quagliotti@example.org>
Traceback (most recent call last):
  File "/home/quagliotti/orders/mail.py", line 88, in send
''', ["uagliotti", "Rosa", "93.184.216.34"]),
    "change.diff": ('''
diff --git a/src/config/ferretto.ts b/src/config/ferretto.ts
index 3b18e51..9daeafb 100644
@@ -4,7 +4,7 @@ export const ferrettoConfig = {
-  apiKey: "k3Jx9Lq2Vb7Nz5Rt8Wc1",
+  apiKey: process.env.API_KEY,
   contact: { name: "Rose Page", phone: "059 1234567" },
''', ["erretto", "k3Jx9Lq2Vb7Nz5Rt8Wc1", "Rose", "Page", "059 1234567"]),
    "git log": ('''
commit 9daeafb9864cf43055ae93beb0afd6c7d144bfa4
Author: Giulia Ferretto <giulia@ferretto-logistica.example>
Date:   Thu Dec 3 10:14:22 2026 +0100

    Fix the discount of the FerrettoInvoice for customer 0012345678
''', ["Giulia", "erretto", "0012345678"]),
    "ssh config": ('''
Host ferretto-prod
    HostName 93.184.216.34
    User quagliotti
    Port 2222
    IdentityFile ~/.ssh/ferretto_ed25519
''', ["erretto", "93.184.216.34", "uagliotti"]),
    "code": ('''
class FerrettoInvoice(Invoice):
    """Invoices of Ferretto Logistica S.r.l., VAT IT01234567890."""
    IBAN = "IT60X0542811101000000123456"

    def total(self) -> Decimal:
        password = os.environ.get("DB_PASSWORD", "Tulip!77river")
        return self.amount * (1 - self.discount)
''', ["erretto", "ogistica", "01234567890", "0542811101000000123456", "Tulip!77river"]),
}


class SourceCode(unittest.TestCase):
    def test_code_stays_as_it_is(self):
        for name, text in CODE.items():
            with self.subTest(name):
                self.assertEqual(sent(text), text)

    def test_all_in_one_session(self):
        """What one file has must not hide words in the next one."""
        text = "\n".join(CODE.values())
        self.assertEqual(sent(text, engine()), text)


class ProjectFiles(unittest.TestCase):
    def test_nothing_private_is_readable(self):
        for name, (text, private) in PROJECT.items():  # sent() proves too that all of it comes back in the answer
            out = sent(text)
            for value in private:
                with self.subTest(name, value=value):
                    self.assertIn(value.lower(), text.lower())
                    self.assertNotIn(value.lower(), out.lower())

    def test_the_rest_stays_readable(self):
        out = "\n".join(sent(text) for text, _ in PROJECT.values())
        for part in ("NODE_ENV=production\nPORT=3000\n", ":5432/orders", "image: postgres:16", "INSERT INTO clubs (id, name, address, phone, created_at) VALUES", 'tags: ["gym", "pool"]',
                     '"plan": "gold",\n  "currency": "EUR"', "id,name,email,phone,plan\n", "replicaCount: 2", "POST /api/v1/orders 201 38ms", "Traceback (most recent call last):",
                     "+  apiKey: process.env.API_KEY,", "Fix the discount of the ", "Port 2222", "return self.amount * (1 - self.discount)", 'os.environ.get("DB_PASSWORD", "'):
            with self.subTest(part):
                self.assertIn(part, out)

    def test_what_the_data_says_is_hidden_in_the_code_too(self):
        """BlueRiver looks like code. The table says that it is a client: from then on it is hidden in the whole session."""
        e = engine()
        self.assertIn("BlueRiver", sent('if (club.name === "BlueRiver") applyDiscount(club);', e))
        sent(PROJECT["seed.ts"][0], e)
        self.assertNotIn("BlueRiver", sent('if (club.name === "BlueRiver") applyDiscount(club);', e))


if __name__ == "__main__":
    unittest.main()
