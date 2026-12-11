//! Exact time: a fraction of a quarter note, as Python's `fractions.Fraction` is used by
//! `tutti.performance.score`. Our own small type (no dependency); music's denominators are tiny,
//! so an overflow is a bug and panics.

use serde::{Deserialize, Deserializer, Serialize, Serializer};
use std::cmp::Ordering;
use std::fmt;
use std::ops::{Add, AddAssign, Div, Mul, Neg, Sub, SubAssign};

/// A reduced fraction, the denominator positive.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Q {
    num: i64,
    den: i64,
}

fn gcd(mut a: i64, mut b: i64) -> i64 {
    a = a.abs();
    b = b.abs();
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

impl Q {
    pub const ZERO: Q = Q { num: 0, den: 1 };
    pub const ONE: Q = Q { num: 1, den: 1 };

    pub fn new(num: i64, den: i64) -> Q {
        assert!(den != 0, "a fraction over zero");
        let g = gcd(num, den).max(1);
        let s = if den < 0 { -1 } else { 1 };
        Q {
            num: s * num / g,
            den: s * den / g,
        }
    }

    pub fn int(n: i64) -> Q {
        Q { num: n, den: 1 }
    }
}

impl Default for Q {
    fn default() -> Q {
        Q::int(0)
    }
}

impl Q {
    pub fn num(self) -> i64 {
        self.num
    }

    pub fn den(self) -> i64 {
        self.den
    }

    pub fn is_zero(self) -> bool {
        self.num == 0
    }

    /// The largest integer not above it (Python's `//` by 1).
    pub fn floor(self) -> i64 {
        self.num.div_euclid(self.den)
    }

    pub fn to_f64(self) -> f64 {
        self.num as f64 / self.den as f64
    }

    /// Parse `3`, `-3`, `3/2`, or a decimal `0.25` (exact: 25/100).
    pub fn parse(s: &str) -> Option<Q> {
        let s = s.trim();
        if let Some((a, b)) = s.split_once('/') {
            let (a, b) = (a.trim().parse::<i64>().ok()?, b.trim().parse::<i64>().ok()?);
            return (b != 0).then(|| Q::new(a, b));
        }
        if let Some((i, f)) = s.split_once('.') {
            if f.is_empty() || !f.bytes().all(|c| c.is_ascii_digit()) || f.len() > 12 {
                return None;
            }
            let neg = i.starts_with('-');
            let ip = if i.is_empty() || i == "-" {
                0
            } else {
                i.parse::<i64>().ok()?.abs()
            };
            let den = 10i64.pow(f.len() as u32);
            let v = ip * den + f.parse::<i64>().ok()?;
            return Some(Q::new(if neg { -v } else { v }, den));
        }
        s.parse::<i64>().ok().map(Q::int)
    }
}

impl fmt::Display for Q {
    /// As Python's `str(Fraction)`: `3`, `3/2`, `-1/4`.
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        if self.den == 1 {
            write!(f, "{}", self.num)
        } else {
            write!(f, "{}/{}", self.num, self.den)
        }
    }
}

impl Add for Q {
    type Output = Q;
    fn add(self, o: Q) -> Q {
        let g = gcd(self.den, o.den);
        let l = self.den / g;
        Q::new(
            self.num.checked_mul(o.den / g).unwrap() + o.num.checked_mul(l).unwrap(),
            l.checked_mul(o.den).unwrap(),
        )
    }
}

impl Sub for Q {
    type Output = Q;
    fn sub(self, o: Q) -> Q {
        self + (-o)
    }
}

impl Neg for Q {
    type Output = Q;
    fn neg(self) -> Q {
        Q {
            num: -self.num,
            den: self.den,
        }
    }
}

impl Mul for Q {
    type Output = Q;
    fn mul(self, o: Q) -> Q {
        let g1 = gcd(self.num, o.den).max(1);
        let g2 = gcd(o.num, self.den).max(1);
        Q::new(
            (self.num / g1).checked_mul(o.num / g2).unwrap(),
            (self.den / g2).checked_mul(o.den / g1).unwrap(),
        )
    }
}

impl Div for Q {
    type Output = Q;
    fn div(self, o: Q) -> Q {
        assert!(o.num != 0, "divided by a zero fraction");
        self * Q::new(o.den, o.num)
    }
}

impl AddAssign for Q {
    fn add_assign(&mut self, o: Q) {
        *self = *self + o;
    }
}

impl SubAssign for Q {
    fn sub_assign(&mut self, o: Q) {
        *self = *self - o;
    }
}

impl PartialOrd for Q {
    fn partial_cmp(&self, o: &Q) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}

impl Ord for Q {
    fn cmp(&self, o: &Q) -> Ordering {
        ((self.num as i128) * (o.den as i128)).cmp(&((o.num as i128) * (self.den as i128)))
    }
}

impl Serialize for Q {
    fn serialize<S: Serializer>(&self, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&self.to_string())
    }
}

impl<'de> Deserialize<'de> for Q {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Q, D::Error> {
        let s = String::deserialize(d)?;
        Q::parse(&s).ok_or_else(|| serde::de::Error::custom(format!("not a fraction: {s:?}")))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn arithmetic_and_python_display() {
        let a = Q::new(1, 10) * Q::int(5);
        assert_eq!(a, Q::new(1, 2));
        assert_eq!((Q::new(3, 8) + Q::new(1, 8)).to_string(), "1/2");
        assert_eq!(Q::new(6, -4).to_string(), "-3/2");
        assert_eq!(Q::new(-1, 2).floor(), -1);
        assert_eq!(Q::new(7, 2) / Q::new(3, 2), Q::new(7, 3));
        assert!(Q::new(1, 3) < Q::new(1, 2));
        assert_eq!(Q::parse("0.25"), Some(Q::new(1, 4)));
        assert_eq!(Q::parse("-3/6"), Some(Q::new(-1, 2)));
        assert_eq!(Q::parse("x"), None);
    }
}
