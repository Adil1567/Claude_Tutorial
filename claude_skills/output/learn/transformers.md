# 📚 The Transformer Architecture

> **Sources:**
> - https://jalammar.github.io/illustrated-transformer/ (Jay Alammar, 2018)
> - https://arxiv.org/abs/1706.03762 (Vaswani et al., "Attention Is All You Need", 2017)
> - https://medium.com/@vishal93ranjan/understanding-transformers-implementing-self-attention-in-pytorch-4256f680f0b3

---

## 🗺️ Overview

### What it is
A sequence-to-sequence architecture that **replaces recurrence entirely with attention**. No RNNs, no convolutions — just matrix multiplications and attention. This makes it fully parallelizable across sequence positions during training (unlike LSTMs which process tokens sequentially).

### High-level structure
```
Input tokens
    │
    ▼
[Embedding + Positional Encoding]
    │
    ▼
┌─────────────────────────────────────────┐
│           ENCODER STACK (×6)            │
│  ┌───────────────────────────────────┐  │
│  │  Multi-Head Self-Attention        │  │
│  │  + Residual + LayerNorm           │  │
│  ├───────────────────────────────────┤  │
│  │  Feed-Forward Network             │  │
│  │  + Residual + LayerNorm           │  │
│  └───────────────────────────────────┘  │
└──────────────────────┬──────────────────┘
                       │ K, V (memory)
    ┌──────────────────▼──────────────────┐
    │           DECODER STACK (×6)        │
    │  ┌─────────────────────────────┐    │
    │  │  Masked Multi-Head          │    │
    │  │  Self-Attention             │    │
    │  │  + Residual + LayerNorm     │    │
    │  ├─────────────────────────────┤    │
    │  │  Cross-Attention            │    │
    │  │  (Q from decoder,           │    │
    │  │   K/V from encoder)         │    │
    │  │  + Residual + LayerNorm     │    │
    │  ├─────────────────────────────┤    │
    │  │  Feed-Forward Network       │    │
    │  │  + Residual + LayerNorm     │    │
    │  └─────────────────────────────┘    │
    └──────────────────┬──────────────────┘
                       │
                       ▼
            Linear → Softmax → token
```

### Scaled Dot-Product Attention (the core operation)
```
Attention(Q, K, V) = softmax( QKᵀ / √dₖ ) · V
```

Step by step per token:
```
1. Project input x into Q, K, V:
   q = x · Wᴼ   (shape: dₖ=64)
   k = x · Wᴷ   (shape: dₖ=64)
   v = x · Wᵛ   (shape: dᵥ=64)

2. Score query against all keys:
   scores = q · Kᵀ          → (1 × seq_len)

3. Scale to stabilize gradients:
   scores /= √dₖ             → prevents softmax saturation

4. Softmax → attention weights:
   weights = softmax(scores)  → sums to 1.0

5. Weighted sum of values:
   output = weights · V       → (1 × dᵥ)
```

### Multi-Head Attention
```
8 parallel attention heads, each with own Wᴼᵢ, Wᴷᵢ, Wᵛᵢ

head_i = Attention(Q·Wᴼᵢ, K·Wᴷᵢ, V·Wᵛᵢ)

MultiHead(Q,K,V) = Concat(head_1, ..., head_8) · Wᴼ
                   └── (seq_len × 512)
```
Each head learns to attend to **different relational patterns** (syntax, coreference, positional proximity, etc.).

### Why √dₖ scaling matters
With dₖ=64, dot products grow in magnitude as dₖ increases → softmax pushes into saturation regions → near-zero gradients. Dividing by √dₖ normalizes variance back to ~1.

### Positional Encoding (sinusoidal)
```
PE(pos, 2i)   = sin(pos / 10000^(2i/d_model))
PE(pos, 2i+1) = cos(pos / 10000^(2i/d_model))
```
Added to input embeddings. Low-frequency dimensions encode absolute position; high-frequency dimensions encode fine-grained locality. Advantage: generalizes to sequence lengths unseen at training time.

### Key hyperparameters (original paper)
| Parameter | Value |
|---|---|
| d_model | 512 |
| d_k = d_v | 64 |
| Attention heads | 8 |
| Encoder/decoder layers | 6 |
| FFN inner dim | 2048 |
| Dropout | 0.1 |

---

## 🔍 Real-World Examples

### Example 1 — Scaled Dot-Product Attention from scratch (PyTorch)

```python
import torch
import torch.nn.functional as F
import math

def scaled_dot_product_attention(Q, K, V, mask=None):
    """
    Q: (batch, heads, seq_len, d_k)
    K: (batch, heads, seq_len, d_k)
    V: (batch, heads, seq_len, d_v)
    """
    d_k = Q.size(-1)
    # (batch, heads, seq_len, seq_len)
    scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(d_k)

    if mask is not None:
        # Decoder causal mask: -inf on upper triangle
        scores = scores.masked_fill(mask == 0, float('-inf'))

    weights = F.softmax(scores, dim=-1)   # rows sum to 1
    return torch.matmul(weights, V), weights  # output + attention map


# Quick sanity check
batch, heads, seq, d_k = 2, 8, 10, 64
Q = torch.randn(batch, heads, seq, d_k)
K = torch.randn(batch, heads, seq, d_k)
V = torch.randn(batch, heads, seq, d_k)

out, attn = scaled_dot_product_attention(Q, K, V)
print(out.shape)   # (2, 8, 10, 64)
print(attn.shape)  # (2, 8, 10, 10)  — attention matrix per head
```

### Example 2 — Multi-Head Attention module

```python
import torch.nn as nn

class MultiHeadAttention(nn.Module):
    def __init__(self, d_model=512, num_heads=8):
        super().__init__()
        assert d_model % num_heads == 0
        self.d_k = d_model // num_heads
        self.h = num_heads

        # Single weight matrix for all heads (more efficient than separate matrices)
        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)
        self.W_o = nn.Linear(d_model, d_model)

    def split_heads(self, x, batch):
        # (batch, seq, d_model) → (batch, heads, seq, d_k)
        return x.view(batch, -1, self.h, self.d_k).transpose(1, 2)

    def forward(self, Q, K, V, mask=None):
        batch = Q.size(0)
        Q = self.split_heads(self.W_q(Q), batch)
        K = self.split_heads(self.W_k(K), batch)
        V = self.split_heads(self.W_v(V), batch)

        x, _ = scaled_dot_product_attention(Q, K, V, mask)

        # (batch, heads, seq, d_k) → (batch, seq, d_model)
        x = x.transpose(1, 2).contiguous().view(batch, -1, self.h * self.d_k)
        return self.W_o(x)
```

**Gotcha:** The W_q/W_k/W_v are implemented as a single `Linear(d_model, d_model)` then reshaped — not 8 separate `Linear(d_model, d_k)` matrices. Numerically equivalent but much faster due to a single GEMM operation.

### Example 3 — Causal masking in the decoder

```python
def causal_mask(seq_len):
    # Lower-triangular matrix of 1s (can attend to current + past only)
    mask = torch.tril(torch.ones(seq_len, seq_len))
    return mask  # 0s become -inf after masked_fill

# At seq_len=5:
# [[1, 0, 0, 0, 0],
#  [1, 1, 0, 0, 0],
#  [1, 1, 1, 0, 0],
#  [1, 1, 1, 1, 0],
#  [1, 1, 1, 1, 1]]
```

**Real-world note:** This is exactly how GPT works — it's a decoder-only Transformer with this causal mask applied at every layer. BERT is encoder-only with no mask (bidirectional). T5 is encoder-decoder like the original.

---

## 🧠 Quiz

**Q1.** Why does the original Transformer use d_k=64 when d_model=512?

**Answer:** To keep per-head computation feasible. With 8 heads and d_model=512, each head operates on 512/8=64 dimensions. The computation is O(d_k²) per head, and total cost stays approximately equal to a single-head model with d_model=512. It's a design choice for efficiency, not a mathematical requirement.

---

**Q2.** (Multiple choice) What happens if you remove the √dₖ scaling factor?

- A) The model trains faster due to larger gradients
- B) Attention weights become near-uniform since softmax saturates with large inputs
- C) The model cannot distinguish between relevant and irrelevant tokens
- D) Positional encodings become ineffective

**Answer: B** (and C is a consequence). With large d_k, dot products grow proportionally to √dₖ in magnitude. Feeding large values into softmax produces near-one-hot distributions → gradients vanish in the softmax. The model fails to learn smooth attention distributions.

---

**Q3.** In the encoder-decoder attention (cross-attention), what are Q, K, V sourced from?

**Answer:** Q comes from the decoder's previous sublayer output. K and V come from the final encoder stack output. This is how the decoder "reads" the encoded source — the decoder token generates a query, which retrieves from the encoder's key-value memory. This is fixed for all decoder layers once encoding is complete.

---

**Q4.** (Multiple choice) Encoder self-attention is bidirectional. Decoder self-attention is causal. Why can't the decoder also be bidirectional?

- A) It would cause gradient explosion during backprop
- B) The decoder generates tokens autoregressively — attending to future tokens would leak ground-truth labels during training
- C) Bidirectional attention is computationally too expensive for the decoder
- D) The positional encoding would become ambiguous

**Answer: B.** During training, the full target sequence is fed to the decoder simultaneously (teacher forcing). Without the causal mask, token at position t can attend to tokens at positions t+1, t+2, ... — which are the labels it's supposed to predict. This is data leakage. At inference time, future tokens literally don't exist, but the mask keeps training/inference behavior consistent.

---

**Q5.** What does the Feed-Forward sublayer do in each encoder block, and why is it position-wise?

**Answer:** The FFN is applied identically and independently to each position's vector: `FFN(x) = max(0, xW₁ + b₁)W₂ + b₂` with inner dim 2048. It's "position-wise" because there are no cross-position interactions (unlike attention). Its role is to transform the attention output through a wider representational bottleneck — essentially letting the model compute nonlinear transformations per-token after mixing context across tokens in the attention step.

---

## 🛠️ Practice Tasks

### Task 1 — Implement and visualize attention weights
**Problem:** Build a minimal single-head attention function and visualize the attention matrix.
1. Create a toy sequence of 6 token embeddings (d_model=16, random or hand-crafted)
2. Create W_Q, W_K, W_V projection matrices (16→8)
3. Compute scaled dot-product attention
4. Plot the 6×6 attention weight matrix using `matplotlib.pyplot.imshow`

**Success criterion:** You get a 6×6 matrix where rows sum to 1.0 (verify with `attn.sum(dim=-1)`). You can visually identify which positions attend to which.

---

### Task 2 — Encoder block with residual + LayerNorm
**Problem:** Implement a single Transformer encoder block from scratch using your `MultiHeadAttention` module.

```python
class EncoderBlock(nn.Module):
    def __init__(self, d_model=512, num_heads=8, d_ff=2048, dropout=0.1):
        # Must include:
        # 1. MultiHeadAttention (self-attention)
        # 2. FFN: Linear(d_model, d_ff) → ReLU → Linear(d_ff, d_model)
        # 3. LayerNorm after each sublayer (Post-LN as in original paper)
        # 4. Dropout + residual: x = LayerNorm(x + Dropout(sublayer(x)))
        pass
```

**Success criterion:** Forward pass with input `(batch=2, seq=10, d_model=512)` produces output of same shape. No NaN losses after a random backward pass.

---

### Task 3 — Pre-LN vs Post-LN: reproduce the training instability
**Problem:** The original paper uses Post-LN. Modern models (GPT-2+, PaLM) switched to Pre-LN.

1. Implement both variants in your `EncoderBlock`
2. Stack 12 encoder blocks of each type
3. Run a training loop (random input, random labels, cross-entropy loss) for 100 steps
4. Plot the gradient norm of the first layer's W_q across steps for both variants

**Success criterion:** Post-LN shows high gradient variance early in training (requires warmup to stabilize). Pre-LN has stable gradient norms from step 1. This explains why modern large models all use Pre-LN.
