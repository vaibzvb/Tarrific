import argparse
import uvicorn
from .app import create_app


def main():
    parser=argparse.ArgumentParser(description='Run the Tariffic fictional EV finance workspace')
    parser.add_argument('--port',type=int,default=8010)
    parser.add_argument('--host',default='127.0.0.1')
    args=parser.parse_args()
    uvicorn.run(create_app(),host=args.host,port=args.port)


if __name__=='__main__':
    main()
