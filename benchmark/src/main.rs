use std::io::{self, BufRead, Write};

fn count_primes(n: u64) -> u64 {
    if n < 2 {
        return 0;
    }
    let n = n as usize;
    let mut sieve = vec![true; n + 1];
    sieve[0] = false;
    sieve[1] = false;
    let mut i = 2;
    while i * i <= n {
        if sieve[i] {
            let mut j = i * i;
            while j <= n {
                sieve[j] = false;
                j += i;
            }
        }
        i += 1;
    }
    sieve.iter().filter(|&&p| p).count() as u64
}

// Multiplies two n x n integer matrices filled with a fixed pattern
// and returns the sum of the product as a checksum.
fn matmul_checksum(n: usize) -> u64 {
    let mut a = vec![0u64; n * n];
    let mut b = vec![0u64; n * n];
    for i in 0..n {
        for j in 0..n {
            a[i * n + j] = ((i + j) % 7) as u64;
            b[i * n + j] = ((i * j) % 5) as u64;
        }
    }
    let mut c = vec![0u64; n * n];
    for i in 0..n {
        for k in 0..n {
            let aik = a[i * n + k];
            for j in 0..n {
                c[i * n + j] += aik * b[k * n + j];
            }
        }
    }
    c.iter().sum()
}

// Allocates mib MiB, fills it with a fixed pattern and reads it back.
// Returns the sum of the bytes as a checksum.
fn memory_checksum(mib: usize) -> u64 {
    let len = mib * 1024 * 1024;
    let mut buf = vec![0u8; len];
    for (i, b) in buf.iter_mut().enumerate() {
        *b = (i % 251) as u8;
    }
    let buf = std::hint::black_box(buf);
    buf.iter().map(|&b| b as u64).sum()
}

// Selects a workload by name. Returns None for unknown names.
fn run_workload(name: &str, n: u64) -> Option<u64> {
    match name {
        "primes" => Some(count_primes(n)),
        "matmul" => Some(matmul_checksum(n as usize)),
        "memory" => Some(memory_checksum(n as usize)),
        _ => None,
    }
}

fn handle_line(line: &str) -> Option<String> {
    let line = line.trim();
    if line.is_empty() {
        return None;
    }
    let mut parts = line.split_whitespace();
    match (parts.next(), parts.next(), parts.next(), parts.next()) {
        // Legacy form: RUN N (same as RUN primes N)
        (Some("RUN"), Some(arg), None, None) => match arg.parse::<u64>() {
            Ok(n) => Some(format!("RESULT {}", count_primes(n))),
            Err(_) => Some("ERROR invalid_number".to_string()),
        },
        // New form: RUN <workload> <n>
        (Some("RUN"), Some(name), Some(arg), None) => match arg.parse::<u64>() {
            Ok(n) => match run_workload(name, n) {
                Some(result) => Some(format!("RESULT {}", result)),
                None => Some("ERROR unknown_workload".to_string()),
            },
            Err(_) => Some("ERROR invalid_number".to_string()),
        },
        _ => Some("ERROR unknown_command".to_string()),
    }
}

fn main() {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out = stdout.lock();

    writeln!(out, "READY").unwrap();
    out.flush().unwrap();

    for line in stdin.lock().lines() {
        let line = match line {
            Ok(l) => l,
            Err(e) => {
                eprintln!("read error: {}", e);
                break;
            }
        };
        if line.trim() == "QUIT" {
            break;
        }
        if let Some(reply) = handle_line(&line) {
            writeln!(out, "{}", reply).unwrap();
            out.flush().unwrap();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn small_values() {
        assert_eq!(count_primes(0), 0);
        assert_eq!(count_primes(1), 0);
        assert_eq!(count_primes(2), 1);
        assert_eq!(count_primes(10), 4);
    }

    #[test]
    fn protocol_vectors() {
        assert_eq!(count_primes(1000), 168);
        assert_eq!(count_primes(10000), 1229);
    }

    #[test]
    fn run_command() {
        assert_eq!(handle_line("RUN 10000").as_deref(), Some("RESULT 1229"));
        assert_eq!(handle_line("RUN 1000").as_deref(), Some("RESULT 168"));
    }

        #[test]
    fn bad_input() {
        assert_eq!(handle_line("RUN abc").as_deref(), Some("ERROR invalid_number"));
        assert_eq!(handle_line("HELLO").as_deref(), Some("ERROR unknown_command"));
        assert_eq!(handle_line("   "), None);
    }

    
    #[test]
    fn matmul_known_values() {
        assert_eq!(matmul_checksum(1), 0);
        assert_eq!(matmul_checksum(4), 302);
        assert_eq!(matmul_checksum(64), 1247680);
    }

    #[test]
    fn memory_known_values() {
        assert_eq!(memory_checksum(1), 131064401);
        assert_eq!(memory_checksum(2), 262139206);
    }

    
    #[test]
    fn workload_commands() {
        assert_eq!(handle_line("RUN primes 1000").as_deref(), Some("RESULT 168"));
        assert_eq!(handle_line("RUN matmul 4").as_deref(), Some("RESULT 302"));
        assert_eq!(handle_line("RUN memory 1").as_deref(), Some("RESULT 131064401"));
        assert_eq!(handle_line("RUN 1000").as_deref(), Some("RESULT 168"));
        assert_eq!(handle_line("RUN foo 1").as_deref(), Some("ERROR unknown_workload"));
        assert_eq!(handle_line("RUN matmul x").as_deref(), Some("ERROR invalid_number"));
    }

}
