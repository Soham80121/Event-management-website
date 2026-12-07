"""Initialize the deployed account store from a trusted terminal."""
import argparse
import getpass

import accounts
from vercel_store import initialize, snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True, help="Match the deployment's ADMIN_EMAIL")
    args = parser.parse_args()
    email = accounts.norm_email(args.email)
    if accounts.email_problem(email):
        parser.error("Enter a valid email address.")
    password = getpass.getpass("EvAtlas admin password: ")
    problem = accounts.password_problem(password)
    if problem:
        parser.error(problem)
    if getpass.getpass("Repeat password: ") != password:
        parser.error("The passwords do not match.")

    initialize()
    with snapshot() as (data_dir, _):
        store = accounts.Store(data_dir)
        if store.by_email(email):
            parser.error("This account already exists. Use the password recovery flow.")
        accounts.init_admin(store, email, password)
    print(f"EvAtlas admin created for {email}.")


if __name__ == "__main__":
    main()
